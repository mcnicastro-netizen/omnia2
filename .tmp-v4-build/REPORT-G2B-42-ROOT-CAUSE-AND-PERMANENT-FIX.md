# REPORT — G2B-42 Root Cause and Permanent Fix (MONGOSH_ECONNREFUSED)

Data: 2026-12-05  
Mandato: **diagnosi definitiva** su evidenze già presenti (G2B-37 → G2B-41)  
Vincoli rispettati: **nessun** nuovo Railway/SSH · **nessun** nuovo mongosh · **nessuna** query/AGG/Production · **nessuna** implementazione codice

Stato problema: **NON RISOLTO** (diagnosi pronta per intervento autorizzato)

---

## Verdetto

**CAUSE_PROSSIMALE DIMOSTRATA.**  
`MONGOSH_ECONNREFUSED` non è un rifiuto di MongoDB remoto né un endpoint sbagliato di mongosh.  
È il **kernel locale** che rifiuta il TCP su `127.0.0.1:27118` perché, nella finestra del connect, **il processo `ssh` figlio che deteneva il socket LISTEN è sparito**, mentre il processo padre `railway connect` resta vivo.

La causa **profonda** del perché quel figlio `ssh` esce resta **ipotesi ordinata** (Railway/canale remoto): richiede **un solo** intervento remoto mirato, non un nuovo ciclo di audit.

---

## 1. Risposte alle sei domande (su evidenze)

### 1. Quale componente rifiuta la connessione?

| Candidato | Verdetto | Base |
|-----------|----------|------|
| mongosh | **No** (è il client) | stderr: `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118` |
| MongoDB remoto | **No** (non si arriva al protocollo Mongo) | ECONNREFUSED è pre-handshake TCP |
| Forwarding Railway (lato remoto) come rifiuto applicativo | **Non osservabile come rifiuto TCP remoto** | il sintomo è locale |
| Listener / processo SSH locale | **Sì — causa prossimale** | G2B-41: pre-gate LISTEN su `ssh` pid=44; post-attempt `listening=false`, pid 44 assente dall’albero; padre pid=28 ancora `proc_alive=true` |
| Kernel TCP locale | **Sì — agente del rifiuto** | niente in ascolto → `ECONNREFUSED` |

**Risposta:** rifiuta il **TCP stack locale** perché il **listener SSH** non c’è più al momento del connect. Non mongosh, non Mongo remoto.

### 2. Endpoint effettivo di mongosh vs listener

| Voce | Valore | Coerente? |
|------|--------|-----------|
| URI forzata | `…@127.0.0.1:27118/…` (script G2B-41) | sì |
| stderr mongosh | `ECONNREFUSED 127.0.0.1:27118` | sì |
| Banner Railway | `Host: 127.0.0.1` / `Port: 27118` | sì |
| `ss` al gate | `LISTEN … 127.0.0.1:27118 … ("ssh",pid=44,fd=4)` | sì |
| AF | `ipv4`, `ipv4_loopback_compatible=true` | sì (IPv6/`::` **escluso** in questo run) |

**Risposta:** mongosh punta a **`127.0.0.1:27118`**, identico al bind del tunnel. Non c’è mismatch di indirizzo/porta.

### 3. Il forwarding SSH punta al MongoDB corretto?

**Prove a favore (locali + identity):**

- `railway connect MongoDB --project 1b31e62e-… --environment production --tunnel-only -P 27118`
- Identity G2B-41: `mongo_service_id=687fe570-…`, `mongo_id_match=true`, `mkox_selected=false`
- Banner: `MongoDB tunnel open`
- Creds: `creds_source=from_user_pass`, `creds_ok=true`

**Prove mancanti (remote):**

- nessun log SSH `-v` / exit code del figlio `ssh`
- nessuna prova che il canale remoto verso il servizio Mongo resti up dopo il banner
- nessun hold del tunnel senza mongosh

**Risposta:** la **selezione servizio** è dimostrata corretta. Che il **forward remoto resti sano** dopo l’apertura **non** è dimostrato; G2B-41 prova solo il collasso del listener **locale**.

### 4. Perché LISTEN al gate e poi ECONNREFUSED?

Perché il gate è un **campione puntuale**, non una garanzia di durata.

Timeline G2B-41 (monotonic_ms):

| Evento | ms | Stato |
|--------|-----|--------|
| `pre_mongosh` | 9891 | LISTEN ok, owner ssh **44**, descendant di **28** |
| `pre_mongosh_recheck` | 9896 | ancora ok (+5 ms) |
| mongosh | (subito dopo) | `ECONNREFUSED 127.0.0.1:27118` |
| `post_attempt_snapshot` | 11516 | **`listening=false`**, owner null; padre **28** vivo; albero `28→11→10→9→1` (**44 assente**) |
| Δ recheck→post | **1620 ms** | listener sparito nella finestra del tentativo |

`listen_means_connectivity=false` era già dichiarato; G2B-41 lo dimostra empiricamente: **LISTEN≠durata del forwarder**.

### 5. Ipotesi escluse vs ancora plausibili

**Escluse (dimostrate false su G2B-41 / catena G2B-31…39):**

| Ipotesi | Perché esclusa |
|---------|----------------|
| Endpoint IPv6/`::` vs client IPv4 | AF ipv4 `127.0.0.1` esplicito |
| Ownership listener non del tunnel | `TUNNEL_LISTENER_OWNER_DESCENDANT` ×2 |
| Probe TCP distruttiva pre-mongosh | `tcp_probe_used=false` |
| Servizio mkOx selezionato per errore | `mkox_selected=false`, id match |
| Fallimento auth Mongo / TLS | non si apre il TCP |
| Padre tunnel già morto al connect | `proc_alive=true` post-attempt |
| URI verso host non-loopback | stderr e URI forzata su 127.0.0.1 |

**Ancora plausibili (ordinate):**

| # | Ipotesi | Prob. | Note |
|---|---------|-------|------|
| H1 | Figlio `ssh` esce (o chiude LISTEN) mentre `railway` padre resta | **Alta — parzialmente dimostrata** | pid 44 sparito, listening false |
| H2 | Canale remoto Railway/Mongo chiude il forward → ssh locale termina | **Media-alta** | spiega H1; non verificata localmente |
| H3 | “Tunnel open” / LISTEN prematuri rispetto al canale remoto | **Media** | coerente; non provata |
| H4 | Interazione WSL/`ssh_askpass` mancante | **Bassa-media** | presente in stderr ma tunnel dichiarato open |
| H5 | `stdin=DEVNULL` destabilizza la sessione | **Bassa** (residuo storico) | stesso pattern da acquire; non isolato |

### 6. Causa radice: dimostrato vs ipotesi

**Dimostrato (causa prossimale):**  
Al connect di mongosh la porta locale `127.0.0.1:27118` **non è più in LISTEN** perché il processo **`ssh` owner del listener non è più presente**, nonostante il Popen `railway` sia ancora alive → il kernel restituisce **ECONNREFUSED**.

**Ipotesi (causa remota/profonda):**  
Il figlio SSH/Railway tear-down del forward (remoto o race post-banner). **Non** dimostrabile senza un intervento remoto unico (vedi §5).

**Difetto locale di modello (dimostrato nel codice/percorso):**  
Il gate considera “pronto” = `proc padre vivo` + `LISTEN istantaneo` + ownership. **Non** monitora la **continuità del pid `ssh` owner**. Quindi classifica come `MONGOSH_ECONNREFUSED` un fallimento che è già `TUNNEL_SSH_CHILD_GONE`.

---

## 2. Ricostruzione tecnica del fallimento G2B-41

### 2.1 Percorso eseguito

```
g2b41_connectivity_once.py
  ├─ identity lock MongoDB 687fe570… (PASS)
  ├─ port 27118 free (PASS)
  ├─ railway variables → URI 127.0.0.1:27118 (PASS)
  ├─ Popen(railway connect MongoDB … --tunnel-only -P 27118)
  │     stdin=DEVNULL, start_new_session=True
  ├─ wait LISTEN ≤25s → ready in 3.359s
  ├─ pre_mongosh_tunnel_gate ×2 → PASS (ssh:44 descendant of 28)
  ├─ mongosh URI --norc --quiet --eval quit(0)  → ECONNREFUSED
  ├─ listener_snapshot → listening=false, ssh:44 gone, parent alive
  └─ killpg cleanup → port free
```

Vincoli auth rispettati nel result: `acquire_invoked=false`, `agg_invoked=false`, `query_documents=false`, `retry=false`, attempts tunnel/mongosh = 1.  
`auth_consumed=true` — l’autorizzazione G2B-41 è stata **consumata** da questo run **FAIL**.

### 2.2 Confronto con G2B-37

Stesso pattern strutturale: gate PASS → mongosh ECONNREFUSED → cleanup terminated / porta libera.  
G2B-41 aggiunge la prova mancante: **`post_attempt_snapshot` con listening=false e assenza del figlio ssh**, con padre ancora vivo.

### 2.3 Nota igiene segreti (secondario, bloccante per condivisione)

Il `scrub()` di G2B-41 redige URI `mongodb://…` ma **non** le righe banner `Password: …` di Railway.  
L’artefatto `g2b41_result.json` conteneva password in chiaro in `stderr_scrubbed`; è stato applicato un **redact di emergenza** sull’artefatto (non è la fix funzionale).  
La correzione permanente dello scrub rientra nel perimetro implementativo successivo.

---

## 3. Prove a sostegno e prove mancanti

### A sostegno

1. `ss_line` pre-mongosh: LISTEN `127.0.0.1:27118` owner `ssh` pid=44  
2. Recheck PASS a +5 ms  
3. mongosh: `ECONNREFUSED 127.0.0.1:27118`  
4. post: `listening=false`, `address_reason=not_listening`, `proc_alive=true` (28)  
5. `proc_tree` post senza pid 44  
6. Identity/service lock corretto; mkOx non selezionato  
7. Zero probe TCP; un solo tentativo

### Mancanti (per chiudere H2/H3)

1. Exit status / segnale del figlio `ssh` (44)  
2. Timestamp esatto di sparizione LISTEN vs start di `connect()` mongosh  
3. Hold tunnel **senza** mongosh per N secondi (morte spontanea vs morte al primo client)  
4. Log verbose SSH/Railway sul canale remoto

---

## 4. Correzione concreta proposta (non implementata)

### 4.1 Fix locale obbligatorio (modello di readiness)

Obiettivo: smettere di trattare un LISTEN puntuale come forward duraturo e **classificare** il caso G2B-41 prima/invece di scaricarlo su mongosh.

Interventi specifici:

1. **Pin dell’owner** all’ingresso in ready: salvare `(listener_owner_pid, starttime, ss_line)`.
2. **`assert_ssh_listener_alive(port, owner_pid, starttime)`** chiamato:
   - subito prima di `mongosh`
   - nello snapshot post-fallimento  
   Se `/proc/<owner>` sparisce o cambia starttime o non c’è più LISTEN con stesso owner → reason stabile:  
   `TUNNEL_SSH_CHILD_EXITED` / `TUNNEL_LISTENER_LOST`  
   (non più solo `MONGOSH_ECONNREFUSED`).
3. **Finestra di stabilità corta** (es. 300–500 ms): stesso owner pid+starttime in LISTEN su `127.0.0.1` per N campioni consecutivi **senza** TCP probe. Se flapping → fail-closed prima di mongosh.
4. **Telemetria minima nel result**: `listener_owner_pid_at_ready`, `listener_owner_pid_pre_mongosh`, `listener_present_post_attempt`, `parent_alive_post_attempt`.
5. **Scrub**: estendere regex a `Password:\s+\S+`, `User:\s+\S+` (banner Railway).

Questo non “crea” il forward remoto, ma:
- elimina la falsa diagnosi “mongosh/network generico”;
- rende accettabile un retry **solo** se una futura auth lo consente esplicitamente e solo su classe `TUNNEL_SSH_CHILD_EXITED` (fuori scope finché non autorizzato);
- prepara l’unico probe remoto utile.

### 4.2 Un solo intervento remoto mirato (se dopo il fix locale serve chiudere H2)

**Non** una serie di audit. Un run autorizzato, connectivity-only:

1. Apri tunnel come G2B-41.  
2. Pin owner ssh.  
3. **Senza mongosh**, campiona LISTEN/owner ogni 100 ms per 10–15 s.  
4. Esiti binari:
   - **A** — owner muore spontaneamente → causa Railway/SSH remota; escalation Railway/config, non altro gate locale.
   - **B** — owner stabile senza client, muore al primo mongosh → first-connection teardown; allora fix lato invocazione client/tunnel Railway.
   - **C** — owner stabile e mongosh PASS → il fix di stabilità+timing locale basta; chiudere H2 come non necessario.

Niente AGG, niente query, niente acquire completo in quel run.

### 4.3 Cosa non proporre

- Nuovo ciclo di audit generico G2B-43…  
- Nuove probe TCP distruttive pre-mongosh  
- Dichiarare “risolto” senza PASS mongosh post-fix  
- Cambi Production DB / variabili Mongo

---

## 5. File interessati (per successiva auth)

| File | Ruolo della modifica |
|------|----------------------|
| `.tmp-v4-build/_g2b22_acquire_once.py` | pin owner, assert continuità, classificazione `TUNNEL_SSH_CHILD_*`, scrub |
| `.tmp-v4-build/_g2b38_fake_tunnel_helpers.py` (o equiv.) | simulare padre vivo + figlio ssh che esce |
| `.tmp-v4-build/_g2b38_offline_suite.py` (T18+) | test offline del nuovo failure mode |
| script operator G2B-41 (Temp, se riusato) | stessi assert + scrub; **non** è SoT prodotto |
| `g2b41_result.json` | solo igiene redact (già fatto emergenza) |

**Non toccare** senza auth dedicata: `_g2b22_agg_ro.js`, Production, Railway project/env, pin out-of-scope.

---

## 6. Test necessari e criteri di accettazione

### Offline (prima di qualsiasi remoto)

| ID | Scenario | Atteso |
|----|----------|--------|
| T18 | Padre alive, LISTEN poi figlio ssh esce prima di mongosh | `TUNNEL_SSH_CHILD_EXITED` (o `LISTENER_LOST`), **mongosh non invocato** oppure invocato solo dopo fail esplicito documentato |
| T19 | Owner stabile ipv4 `127.0.0.1` per finestra N | gate PASS |
| T20 | Flapping owner/LISTEN | fail-closed, no mongosh |
| T21 | Scrub banner `Password:` / `User:` | assenti in stderr_scrubbed |
| Regressione | T01–T17 esistenti | ancora verdi |

### Remoto (solo con nuova auth Founder, un tentativo)

| Criterio | PASS | FAIL |
|----------|------|------|
| Classificazione | `MONGOSH_CONNECTED` **oppure** `TUNNEL_SSH_CHILD_EXITED` con telemetria owner | generico `MONGOSH_ECONNREFUSED` senza snapshot owner |
| Identity | MongoDB `687fe570…`, mkOx non selected | mismatch |
| Side-effect | no AGG/query/docs; tunnel chiuso; porta libera | leftover / acquire |

Il problema si dichiara **risolto** solo con `MONGOSH_CONNECTED` (connectivity) e cleanup pulito — **non** con sola miglioria diagnostica.

---

## 7. Perimetro esatto della successiva autorizzazione Founder

Chiedere **una** delle seguenti, in ordine:

### Auth A — solo implementazione locale (consigliata subito)

`OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE`  
Scope: fix readiness/owner-continuity + scrub + test offline T18–T21 nei file §5.  
**Escluso:** Railway, SSH live, mongosh remoto, AGG, merge `main`, Production.

### Auth B — un solo run remoto di discriminazione H2 (dopo Auth A, o insieme se il Founder vuole)

Connectivity-only: tunnel hold ± un mongosh `quit(0)`, telemetria owner, **un** tentativo, no acquire/AGG/query.  
Serve se dopo Auth A si vuole chiudere H2/H3 prima di un retry acquisizione RO.

### Auth C — retry acquisizione RO completa

Solo dopo Auth A (e idealmente dopo B se H2 non chiusa).  
Fuori scope di G2B-42.

---

## 8. SHA / artefatti di riferimento

| Artefatto | Note |
|-----------|------|
| `.tmp-v4-build/g2b41_result.json` | run G2B-41 FAIL; password banner redacted emergenza |
| `REPORT-G2B-37-PRODUCTION-RO-ACQUISITION.md` | stesso sintomo senza snapshot owner post |
| `REPORT-G2B-38-END-TO-END-ANALYSIS-AND-REMEDIATION-PLAN.md` | piano; G2B-42 lo chiude sul proximate cause |
| Script Temp `g2b41_connectivity_once.py` | percorso effettivamente eseguito |

---

## 9. STOP

- Diagnosi completata.  
- Problema **non** dichiarato risolto.  
- **Nessuna** implementazione eseguita in G2B-42.  
- **Nessuna** operazione remota nuova.  
- Prossimo passo: Founder valuta Auth A (fix locale) ± Auth B (un discriminatore remoto).
