# REPORT — G2B-30 Root Cause Analysis (Tunnel after G2B-29)

Data: 2026-12-05  
Mandato: diagnosi forense locale · **sola lettura** · **nessuna** Production / Railway / mongosh  
Fonti: report G2B-23…29 · `_g2b22_acquire_once.py` · `g2b24_offline_result.json` · `g2b22_result.json` (run G2B-29)

## Verdetto

**ROOT_CAUSE_PARTIALLY_CONFIRMED**

| Livello | Stato |
|---------|--------|
| Meccanismo del falso “usable” | **CONFERMATO** |
| Trigger Railway specifico (teardown dopo client disconnect) | **non univocamente dimostrato** (altamente coerente) |
| Exit del processo tunnel tra gate e mongosh | **ESCLUSO** dalle evidenze G2B-29 |

---

## 1. Sequenza temporale G2B-29 (gate → mongosh)

Fonte: `g2b22_result.json` / REPORT-G2B-29.

| Tempo UTC | Evento | Evidenza |
|-----------|--------|----------|
| 10:07:26 | Start launcher | `G2B29_START` |
| (pre-tunnel) | `railway variables` | `before_tunnel=true`, rc 0 |
| ~+2.5s ready | tunnel ready | `listener_ready=true`, `tcp_ready=true`, pid 84 |
| 10:07:35 | **gate PASS** | `TUNNEL_USABLE_PRE_MONGOSH`, `proc_alive=true`, `tcp_ok=true` |
| 10:07:35→37 | costruzione argv + `subprocess.run(mongosh…)` | codice L779–791 |
| ≤10:07:37 | mongosh FAIL | `ECONNREFUSED 127.0.0.1:27118`, rc 1 |
| post | cleanup | `reason=terminated` → processo **ancora vivo** al SIGTERM |
| 10:07:37 | fine | porta 27118 libera |

Gap gate→errore mongosh: **≤ ~2 s**. Nessun retry.

---

## 2. Come funziona la probe TCP (codice)

```117:122:.tmp-v4-build/_g2b22_acquire_once.py
def tcp_ok(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
```

Comportamento esatto:

1. **connect** TCP verso `127.0.0.1:port`
2. successo → `return True`
3. uscita dal `with` → **close** immediata del socket client

Non mantiene sessione. Non verifica forwarding Mongo. Non garantisce un secondo client successivo.

Il gate (L125–158) se `alive` chiama proprio questa probe e, se ok, emette `TUNNEL_USABLE_PRE_MONGOSH`.

Ready iniziale (L690–692) può già aver eseguito **una o due** `tcp_ok` prima del gate (oltre a eventuale `port_listening`).

---

## 3. La probe può consumare un listener one-shot?

| Affermazione | Stato |
|--------------|--------|
| La probe è un client TCP completo (connect+close) | **dimostrato dal codice** |
| Su un listener one-shot (accept una volta poi unbind, processo vivo) la prima probe lascia il successivo connect in ECONNREFUSED | **dimostrato offline G2B-24** (scenario oneshot → gate `TUNNEL_LOST`) |
| Il gate attuale, se la **sua** probe riesce, dichiara usable e autorizza mongosh **senza** ulteriore verifica post-close | **dimostrato dal codice L136–777** |
| Quindi il gate **può** certificare usable un tunnel che la probe stessa ha appena reso inutilizzabile per il client successivo | **CONFERMATO come proprietà del design** |

Non è ancora dimostrato al 100% che il CLI Railway sia one-shot-after-disconnect; è l’ipotesi più coerente con: probe/gate OK + processo vivo + mongosh ECONNREFUSED (stesso pattern di G2B-22/G2B-23).

---

## 4. PID / PGID / figli / I/O / terminazione

| Aspetto | Evidenza G2B-29 |
|---------|-----------------|
| PID/PGID | 84 / 84 (`start_new_session`) |
| Exit processo prima di mongosh | **No** — cleanup `terminated` non `already_exited` |
| stdout/stderr tunnel | stringhe vuote nel result (poco utili) |
| Figlio listener vs padre CLI | non osservabile dal result (nessun albero processi) |

**Escluso:** “il processo Railway è terminato tra gate e mongosh”.

**Resta aperto:** listener/forwarding interno caduto mentre il padre resta in vita.

---

## 5. Offline G2B-24 vs realtà G2B-29

| Scenario offline | Cosa testa | Corrisponde a G2B-29? |
|------------------|------------|------------------------|
| oneshot | readiness consuma accept → **gate FAIL** | **No** — in G2B-29 il gate è **PASS** |
| stable | multi-accept persistente → gate PASS + mongosh simulato | **No** — Railway non si è comportato da listener stabile |
| early_exit | processo morto → EXITED | **No** — processo vivo |

**Lacuna dei test G2B-24:** manca lo scenario

> “probe del gate **riesce**, poi **subito** un secondo connect fallisce, con processo ancora vivo”

cioè il falso positivo `TUNNEL_USABLE_PRE_MONGOSH` seguito da ECONNREFUSED — esattamente G2B-29.

Differenza simulazione↔reale: offline “stable” assume listener non distrutto dalla probe; il Production tunnel osservato **non** offre quella garanzia.

---

## 6. Il gate può dichiarare usable un tunnel non più disponibile?

**Sì — confermato.**

Condizione sufficiente nel codice attuale:

1. `proc.poll() is None`
2. una `tcp_ok` (connect+close) riesce **in quell’istante**
3. → `ok=True` → mongosh viene invocato
4. **nessun** check dopo la close della probe e prima di mongosh

Quindi `TUNNEL_USABLE_PRE_MONGOSH` significa solo: “un connect di prova è riuscito un attimo fa”, **non**: “il prossimo client (mongosh) riuscirà”.

---

## 7. Perché G2B-24 non ha impedito il fallimento

G2B-24 ha risolto solo il caso in cui la ri-validazione **fallisce** (blocca mongosh).  
G2B-29 fallisce nel caso in cui la ri-validazione **passa** ma è:

- non holding,
- potenzialmente **distruttiva**,
- non seguita da un client che riusa la stessa sessione TCP.

Il rischio era già in G2B-23 (H1: decade dopo probe connect+close). G2B-24 ha aggiunto un’altra probe della stessa famiglia, non ha eliminato il rischio.

---

## 8. Ipotesi ordinate (non tutte confermate)

| Rank | Ipotesi | Evidenza | Stato |
|------|---------|----------|--------|
| H-A | Probe gate (connect+close) lascia il listener inutilizzabile per mongosh | design `tcp_ok`; timeline gate PASS→ECONNREFUSED; processo vivo | **meccanismo confermato**; trigger Railway **parziale** |
| H-B | Race asincrona indipendente dalla probe | gap ≤2s | possibile, non necessaria |
| H-C | Processo tunnel exit tra gate e mongosh | cleanup `terminated` | **falsificata** |
| H-D | Credenziali/URI errati | errore è ECONNREFUSED locale, non auth Mongo | **esclusa** come causa primaria |
| H-E | mkOx / identity sbagliata | identity PASS, mkOx non selezionato | **esclusa** |

---

## 9. Correzione minima proposta (**non implementata**)

**Principio:** non certificare “usable” con una connect+close che non sarà il client reale.

### Opzione minima raccomandata

In `pre_mongosh_tunnel_gate` / percorso pre-mongosh:

1. Verificare solo `proc.poll() is None` + stato **LISTEN** non distruttivo (`ss`/equiv. senza `create_connection`), **oppure**
2. Eliminare la probe TCP pre-mongosh e far sì che **mongosh sia il primo client TCP** dopo ready basato su LISTEN; fallimenti mongosh restano fail-closed senza retry.

Evitare: nuove probe `tcp_ok` aggiuntive; retry di `railway connect`; holding socket complesso salvo auth dedicata.

Opzionale di rinforzo (fase successiva): ready iniziale senza `tcp_ok` distruttivo (solo LISTEN), per non consumare il tunnel prima del gate/mongosh.

### Test offline necessari (da fare in implementazione futura)

1. **`probe_then_second_connect_fails`** (riproduce G2B-29): listener che dopo *ogni* client disconnect chiude il listen ma tiene vivo il processo → gate attuale deve risultare **falso positivo** (PASS poi secondo connect FAIL); gate corretto non deve dichiarare usable tramite connect+close, oppure non deve usare quella probe.
2. **`listen_only_then_first_client_ok`**: LISTEN senza probe → primo client (simulato mongosh) PASS su listener stabile.
3. Conservare oneshot/early_exit/stable come regressione.

Finché il test (1) non passa sulla correzione, **non** dichiarare tunnel pronto per Production.

---

## 10. Sintesi

| Domanda | Risposta |
|---------|----------|
| Causa | **Parzialmente confermata:** il gate G2B-24 certifica usability con una probe TCP connect+close non holding; G2B-29 mostra PASS del gate e immediato ECONNREFUSED di mongosh con processo tunnel ancora vivo |
| Punto codice | `tcp_ok` L117–122; `pre_mongosh_tunnel_gate` L138–147; invocazione mongosh L786+ senza re-check post-probe |
| Perché G2B-24 non basta | Blocca solo probe fallita; non evita falso positivo / distruzione da probe riuscita |
| Correzione | Verifica non distruttiva + mongosh come primo client TCP; test offline che riproduca PASS-then-ECONNREFUSED |

**Esito formale: ROOT_CAUSE_PARTIALLY_CONFIRMED**

Nessuna implementazione. Nessuna Production. STOP.
