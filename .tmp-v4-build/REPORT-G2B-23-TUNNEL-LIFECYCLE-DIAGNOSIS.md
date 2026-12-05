# REPORT — G2B-23 Tunnel Lifecycle Diagnosis

Data: 2026-12-05  
Mandato: diagnosi mirata locale · **nessuna** connessione Railway/Mongo · **nessuna** modifica codice · **nessuna** acquisizione  
Fonte primaria: `.tmp-v4-build/g2b22_result.json` (`timestamp_utc`: `2026-12-05T08:20:31Z`)  
Codice: `.tmp-v4-build/_g2b22_acquire_once.py`  
Auth G2B-22: **consumata** (acquisizione già eseguita e FAIL) · nuova acquisizione: **non** in scope

## Esito

**ROOT_CAUSE_NOT_CONFIRMED** (trigger ultimo della scomparsa del listener)

**MECHANISM_CONFIRMED** (perché `tcp_ready=true` e poi `ECONNREFUSED` sono compatibili)

---

## 1. Sequenza temporale ricostruita

Riferimenti: `_g2b22_acquire_once.py` `main()` L511–816; evidenza `g2b22_result.json`.

| # | Fase | Dove (codice) | Evidenza run G2B-22 |
|---|------|---------------|---------------------|
| T0 | Auth + integrity + RO gates | L512–545 | integrity/checks tutti `true` |
| T1 | Identity Railway | L567–580, `verify_railway_identity` L298–377 | `identity.ok=true`; MongoDB `687fe570…`; mkOx non selezionato |
| T2 | Precondizione porta libera | L554–565 | non `LOCAL_PORT_BUSY` (pass) |
| T3 | `Popen(railway connect … --tunnel-only -P 27118)` | L582–607 | `owned_pid=62`, `start_new_session=True`, `stdin=DEVNULL`, stdout/stderr in PIPE + thread `drain` |
| T4 | Loop readiness ≤25s | L613–622 | `elapsed_s_to_ready=2.139`; `listener_ready=true`; `tcp_ready=true`; `early_exit_rc=null` |
| T5 | Snapshot meta tunnel (immutabile da qui) | L623–639 | stderr tunnel registrato: **vuoto**; **stdout tunnel non persistito** |
| T6 | `build_local_uri_from_vars()` → `railway variables … --json` | L662, L380–441 | `creds_source=from_user_pass`; **nessun** re-check porta/PID |
| T7 | `mongosh` URI `127.0.0.1:27118` | L700–713 | `rc=1`; stderr: `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118` |
| T8 | Cleanup `kill_owned_tree(proc)` | L732–733, L133–160 | `cleaned=true`, `reason=terminated`, `pid=pgid=62` |

Nota: la libreria pin-ata `/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py` è verificata in `integrity()` ma **non** è usata per aprire il tunnel in G2B-22: il connect è inline in `acquire_once`.

---

## 2. Il processo tunnel resta attivo fino a mongosh?

**Sì, il processo Popen era ancora vivo dopo il fallimento di mongosh.**

Dimostrazione da `kill_owned_tree` (L137–148):

- se `proc.poll() is not None` → `reason=already_exited`
- nel result: `reason=terminated` → al cleanup `poll()` era `None`, quindi SIGTERM su process group

Quindi **non** è dimostrato che il CLI `railway connect` sia uscito prima di mongosh.  
È dimostrato che **al momento di mongosh non c’era un accept su `127.0.0.1:27118`**, mentre il processo padre risultava ancora presente.

Implicazione: possibile listener figlio/caduto, tunnel SSH droppato con processo CLI zombie/attivo, o binding non più valido — **senza** exit del PID 62.

---

## 3. Cosa misura davvero `tcp_ready`?

```117:122:.tmp-v4-build/_g2b22_acquire_once.py
def tcp_ok(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
```

```618:621:.tmp-v4-build/_g2b22_acquire_once.py
            if port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.35):
                listen_ok = True
                tcp_ready = bool(tcp_ok("127.0.0.1", LOCAL_PORT, 1.5))
                break
```

| Proprietà | Stato |
|-----------|--------|
| È una connessione TCP reale a `127.0.0.1:port` | **Sì** (al momento del probe) |
| Verifica che il tunnel resti usable per tutta la sessione mongosh | **No** |
| Ri-verifica dopo `railway variables` | **No** |
| Ri-verifica immediatamente prima di mongosh | **No** |
| Distingue “CLI vivo” da “porta ancora in listen” | **No** |
| `port_listening` via substring `":{port}"` in `ss` | fragile (non causa unica qui: anche `tcp_ok` era true) |

`tcp_ready=true` certifica solo: **in T4** qualcuno ha accettato un connect di prova (poi chiuso dal `with`).  
Non certifica permanenza del listener fino a T7.

---

## 4. PID/PGID, figli, I/O, attese, exit

| Aspetto | Comportamento attuale | Rilevanza |
|---------|----------------------|-----------|
| `start_new_session=True` | session leader; `killpg(pid)` | cleanup ha funzionato (`terminated`) |
| `stdin=DEVNULL` | nessun TTY | ipotesi: CLI può degradare il tunnel su EOF stdin — **non dimostrata** |
| stdout/stderr PIPE + `drain` | evita fill-block; result tiene solo stderr (vuoto) | stdout tunnel **perso** per diagnosi |
| Attesa ready | poll 0.3s, break al primo success | nessuno settle/re-check |
| Gap T4→T7 | `railway variables` sincrono | latenza senza watchdog sul tunnel |
| Retry | `retry=false`, attempts=1 | conforme perimetro; non causa del ECONNREFUSED |
| Exit mongosh | rc=1, stderr ECONNREFUSED | acquisizione non avviata |

---

## 5. Causa di `ECONNREFUSED` — dimostrato vs ipotesi

### Dimostrato (MECHANISM_CONFIRMED)

1. In T4 esisteva un endpoint TCP accettante su `127.0.0.1:27118`.
2. In T7 mongosh ha ricevuto **ECONNREFUSED** sulla **stessa** destinazione → **nessun** listener accettante in T7.
3. Il processo `railway connect` (PID 62) era **ancora vivo** in T8.
4. Tra T4 e T7 il codice esegue obbligatoriamente `build_local_uri_from_vars()` **senza** riaccertare porta/PID.
5. I flag `listener_ready`/`tcp_ready` nel JSON sono uno **snapshot stale**, non lo stato al momento di mongosh.

Quindi il FAIL non contraddice i flag ready: misura **tempi diversi**.  
Non è un fallimento di identity Railway né di selezione servizio.

### Non dimostrato (ROOT_CAUSE_NOT_CONFIRMED sul trigger)

Perché il listener è scomparso mentre il processo restava vivo — ipotesi ordinate per evidenza:

| Rank | Ipotesi | Evidenza a favore | Evidenza contro / lacuna | Test locale che distingue |
|------|---------|-------------------|--------------------------|---------------------------|
| H1 | Tunnel/listener decade dopo il probe TCP di readiness (connect+close) o durante il gap | Compatibile con alive+ECONNREFUSED; gap reale nel codice | Nessun log tunnel stdout | Mock: listener che chiude dopo 1 accept → codice attuale marca ready poi mongosh rifiuta |
| H2 | Secondo invoco `railway variables` interferisce con `railway connect` concorrente | Variabili subito dopo ready; stesso CLI | Nessuna prova CLI; stderr vuoto | Offline non sufficiente; richiederebbe osservazione live autorizzata (fuori scope ora) |
| H3 | Figlio che bind-a la porta muore; padre resta | `terminated` non `already_exited` | Nessun albero processi nel result | In un run futuro (auth): snapshot `ss`+`ps` prima di mongosh — non ora |
| H4 | `stdin=DEVNULL` / assenza TTY fa cadere il forwarding | pattern tipico CLI | non osservato nei log | Confronto futuro con stdin pipe aperta — auth richiesta |
| H5 | Falso positivo `port_listening` | substring debole | `tcp_ready` era true via socket reale | meno probabile come causa unica |

---

## 6. Correzione minima proposta (**non implementata**)

**File:** `_g2b22_acquire_once.py`  
**Funzione:** `main()` (blocco post-ready / pre-mongosh); eventuale helper nuovo `assert_tunnel_usable(proc, port)`.

### Comportamento attuale

1. Ready one-shot → fetch variables → mongosh.  
2. Nessun check `proc.poll() is None` né `tcp_ok` immediatamente prima di mongosh.  
3. Snapshot ready può essere già falso.

### Comportamento corretto (minimo)

1. **Preferenza A (ordine):** risolvere URI/`railway variables` **prima** di aprire il tunnel (credenziali non dipendono dal tunnel locale), poi aprire tunnel, poi ready, poi mongosh con gap minimo.  
2. **Obbligatorio comunque:** subito prima di `mongosh`:
   - se `proc.poll() is not None` → FAIL `TUNNEL_EXITED_BEFORE_MONGOSH` (no mongosh);
   - se non `tcp_ok("127.0.0.1", LOCAL_PORT)` → FAIL `TUNNEL_LOST_BEFORE_MONGOSH` (no mongosh);
   - registrare nel result: `pre_mongosh_proc_alive`, `pre_mongosh_tcp_ok`, eventuale coda stdout/stderr tunnel.  
3. Opzionale di rinforzo: breve settle (es. 2× `tcp_ok` a 200–500ms) senza retry di nuovo `railway connect`.  
4. Persistire anche `stdout_scrubbed` del tunnel (oggi solo stderr).

**Fuori scope minimo:** cambiare CLI Railway, nuovo tunnel_lib, retry connect (vietato dal perimetro G2B-22 originale).

### Rischi e protezioni

| Rischio | Protezione |
|---------|------------|
| Ampliare perimetro acquisizione | Solo lifecycle locale; niente nuovi comandi Mongo |
| Mascherare FAIL con retry | Vietato; solo fail-closed più preciso |
| Rompere pin SHA AGG | Non toccare `_g2b22_agg_ro.js` |
| Modificare acquire cambia solo ACQ | Nessun pin SHA su ACQ in `EXPECT` oggi; comunque auth implementazione dedicata |

### Test offline verificabili (senza Railway/Mongo)

1. **Mock listener one-shot:** processo che `listen` → `accept` una volta → `close`+unbind; driver che replica loop ready di acquire → poi secondo `tcp_ok` deve fallire; assert che la guard pre-mongosh proposta classifichi `TUNNEL_LOST_BEFORE_MONGOSH`.  
2. **Mock listener stabile:** resta in listen durante un `sleep` che simula `variables`; pre-mongosh check PASS.  
3. **Mock early exit:** processo esce dopo ready; pre-mongosh deve vedere `TUNNEL_EXITED_BEFORE_MONGOSH`.  
4. **Non** invocano `railway`, `mongosh` reale, né porte Production.

Questi test dimostrano che la correzione rende **coerenti** ready e avvio client; **non** dimostrano da soli H2/H3/H4 in Production.

---

## 7. Perimetro rispettato in G2B-22 (richiamo)

Dal result: `query_documents=false`, `acquire_documents=false`; aggregazione non completata; un tunnel, un mongosh; cleanup `cleaned=true`.  
Nessuna lettura documenti / scrittura.

---

## 8. Verdetto diagnosi

| Voce | Stato |
|------|--------|
| Identity / servizio / auth Railway come causa del FAIL mongosh | **esclusi** (PASS nel result) |
| Meccanismo ready→ECONNREFUSED | **MECHANISM_CONFIRMED** (snapshot stale + listener assente in T7 + PID ancora vivo) |
| Trigger ultimo caduta listener | **ROOT_CAUSE_NOT_CONFIRMED** |
| Difetto codice agibile | **Sì** — assenza di re-validazione pre-mongosh (+ ordinamento variables prima del tunnel) |
| Implementazione | **non eseguita** — richiede autorizzazione Founder dedicata |
| Nuova acquisizione Production | **non autorizzata** qui |

**Esito formale: ROOT_CAUSE_NOT_CONFIRMED**

STOP.
