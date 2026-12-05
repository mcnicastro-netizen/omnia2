# REPORT — G2B-38 End-to-End Analysis and Remediation Plan

Data: 2026-12-05  
Mandato: analisi diagnostica/progettuale · **sola lettura** · **nessuna** modifica codice · **nessuna** Production / Railway / tunnel / mongosh  
Fonti: codice effettivo in `.tmp-v4-build/` · report G2B-22 → G2B-37 · `g2b22_result.json` (run G2B-37)

## Verdetto

**REMEDIATION_PLAN_READY**

Il percorso operativo è ricostruito end-to-end. Le cause **confermate** (storiche e strutturali) e le cause **aperte** (G2B-37 ECONNREFUSED post-gate) sono distinte. Esiste un piano di correzione **coordinato**, ordinato per priorità, con suite offline capace di riprodurre i difetti lato codice e di classificare gli errori. La readiness del forwarding Railway reale resta **non dimostrabile offline** e richiede telemetria preventiva prima di qualsiasi nuova auth Founder.

---

## 1. Ricostruzione completa del percorso

### 1.1 Catena effettiva (non documentale)

```
_g2b22_run_once.sh                          ← ingresso operativo Cursor
  ├─ gate env: G2B22A_STATIC_ACCEPTANCE≠1
  ├─ gate env: G2B22_EXECUTE=1
  ├─ export G2B22_ALLOW_ACQUIRE=1
  ├─ export G2B22_LIVE_AUTH = stringa tecnica "G2B-22 …" (embedded)
  └─ python3 _g2b22_acquire_once.py
        ├─ require_auth()
        ├─ integrity()                      ← hash pin EXPECT (NON esegue i pin)
        ├─ static_ro_gates()                ← LIVE_LIB + STATIC + regex AGG
        ├─ LOCAL_PORT_BUSY check            ← ss OR tcp_ok (legacy)
        ├─ verify_railway_identity()        ← whoami / list / service list
        ├─ build_local_uri_from_vars()      ← variables BEFORE tunnel
        ├─ Popen(railway connect --tunnel-only -P 27118)
        │     start_new_session=True
        ├─ wait ≤25s: port_listening only   ← no TCP probe (G2B-31)
        ├─ pre_mongosh_tunnel_gate()        ← ss + classify_listener_owner (G2B-35)
        ├─ mongosh URI@127.0.0.1:27118 + load(_g2b22_agg_ro.js)
        └─ kill_owned_tree() / finally
```

**Fatto:** `RUNNER` / `TUN_LIB` / `LAUNCHER` (`_g2b21e_launcher_lf.sh`) / `DIAG` sono **solo pin di integrity**. Il tunnel live è **inline** in `acquire_once` via `Popen(railway connect…)`.  
**Fatto:** V5.1.8 non apre connessioni remote nel flusso G2B-22 (`v518_never_remote` check).

### 1.2 Passo per passo

| # | Passaggio | File / funzione | Input | Output | Processi | Successo | Fallimento | Timeout | Race / note |
|---|-----------|-----------------|-------|--------|----------|----------|------------|---------|-------------|
| 1 | Launcher | `_g2b22_run_once.sh` | env Founder | rc + copia result | bash → python3 | EXECUTE=1 | exit 90/91 | — | CRLF → G2B-26 FAIL (corretto G2B-27) |
| 2 | Auth | `require_auth` | env | SystemExit o continua | — | auth match | STOP:* | — | stringa ancora etichettata G2B-22 |
| 3 | Integrity | `integrity` | EXPECT SHA | ok/checks | I/O | tutti match | STOP:INTEGRITY rc10 | — | **acquire stesso non pinato** |
| 4 | RO policy | `static_ro_gates` | AGG + libs | ok | subprocess check | no forbidden | STOP:RO_POLICY rc11 | — | |
| 5 | Porta libera | `main` L823 | 27118 | — | — | libera | LOCAL_PORT_BUSY rc18 | tcp 0.5s | **usa ancora `tcp_ok`** |
| 6 | Identity | `verify_railway_identity` | RAIL CLI | identity | railway | project/env/MongoDB | STOP:IDENTITY rc14 | 90s/cmd | esclude mkOx |
| 7 | Creds | `build_local_uri_from_vars` | variables JSON | URI localhost | railway | user/pass o rewrite | STOP:CREDS rc20 | 90s | **prima** del tunnel (G2B-24) |
| 8 | Tunnel | `Popen` L905 | tunnel_argv | proc pid | railway + figli | — | — | — | session leader = pid |
| 9 | Ready | loop L918–928 | ss LISTEN | listen_ok | — | LISTEN ≤25s | TUNNEL_NOT_READY | 25s / 0.3s | `tcp_ready` = nome legacy; = LISTEN |
| 10 | Gate | `pre_mongosh_tunnel_gate` | proc, port | gate dict | ss, /proc | owner direct/descendant | reason fail-closed | ss 5s | **zero** TCP probe |
| 11 | mongosh | `subprocess.run` L1027 | URI + eval | stdout JSON | mongosh | payload.ok | ACQUIRE_* | 90s | **primo client TCP previsto** |
| 12 | AGG | `_g2b22_agg_ro.js` | sessione | JSON RO | in mongosh | acquisitionComplete | errori parziali | budget 30s | no find/docs |
| 13 | Cleanup | `kill_owned_tree` | proc | cleaned | killpg | SIGTERM/KILL | reason | 5s+3s | also `finally` |

### 1.3 Gate G2B-35 — comportamento effettivo

1. `proc.poll() is None` altrimenti `TUNNEL_EXITED_BEFORE_MONGOSH`.
2. `ss -ltnp` (fallback `-ltn`): prima riga che matcha `:{port}` → LISTEN + `pid=N`.
3. `classify_listener_owner(tunnel_pid, owner_pid)`:
   - direct (stesso PID + starttime) → PASS
   - descendant (catena ppid + starttime ancestor) → PASS
   - PGID-only senza descent → FAIL `…PGID_ONLY_UNPROVEN`
   - foreign / unreadable / reuse → FAIL
4. `tcp_probe_used` sempre `False`. Campo `host` è solo metadato.

### 1.4 Controlli di sicurezza (effettivi)

| Controllo | Stato nel codice |
|-----------|------------------|
| Fail-closed gate | sì |
| Zero probe TCP nel gate / ready | sì (G2B-31/35) |
| Zero retry tunnel/mongosh | sì (`attempts=1`, `retry=False`) |
| Un solo mongosh | sì |
| Scrub segreti in log | sì (`scrub_text`, URI redacted) |
| No lettura documenti | sì (AGG allowlist + FORBIDDEN) |
| Cleanup process group | sì (`killpg`) |
| `tcp_ok` residuo | sì — **solo** precondizione porta e leftover post-mongosh |

### 1.5 Percorsi alternativi / legacy

| Elemento | Ruolo attuale |
|----------|---------------|
| `_g2b22_bootstrap_run.py` | **non** nel percorso operativo raccomandato (LF rewrite side-effect) |
| `tcp_ok` / `create_connection` | legacy; fuori gate; ancora in busy/leftover |
| `EXPECT["launcher"]` → `_g2b21e_launcher_lf.sh` | pin integrity ≠ launcher eseguito (`_g2b22_run_once.sh`) |
| Note comando gate “G2B-24” | metadato stale; implementazione = G2B-35 |
| V5.1.8 runner/tunnel_lib | pin only |

### 1.6 Gap strutturali (comportamento effettivo)

Tra gate PASS (T0) e connect mongosh (T1):

| Gap | Verificato? |
|-----|-------------|
| Listener ancora presente | **no** |
| Owner ancora valido | **no** |
| Proc tunnel ancora vivo | **no** (non ri-letto) |
| Bind address / famiglia IP match URI `127.0.0.1` | **no** |
| Forwarding Railway operativo | **no** (by design: mongosh = primo client) |
| Snapshot post-fail pre-cleanup | **no** |

---

## 2. Cronologia difetti G2B-22 → G2B-37

### 2.1 Tabella sintetica

| Step | Tipo | Verdetto | Difetto emerso | Correzione successiva |
|------|------|----------|----------------|------------------------|
| G2B-22 | Production RO | FAIL | ECONNREFUSED dopo ready (`tcp_ok`) | diagnosi G2B-23 |
| G2B-22A/B | static/impl | PASS offline | `$collStats` / bootstrap | AGG pinato |
| G2B-23 | RCA | MECHANISM_CONFIRMED | ready stale; probe ≠ permanenza | — |
| G2B-24 | impl | PASS offline | variables prima del tunnel + gate | gate ancora con `tcp_ok` |
| G2B-25 | ready | READY | — | — |
| G2B-26 | Production | FAIL | launcher **CRLF** | G2B-27 LF |
| G2B-27 | remediazione | PASS | LF launcher | — |
| G2B-28 | pin | READY | run_once non in EXPECT | residuo accettato |
| G2B-29 | Production | FAIL | gate PASS (`tcp_ok`) → ECONNREFUSED | G2B-30 RCA |
| G2B-30 | RCA | PARTIAL | probe distruttiva / one-shot | G2B-31 toglie probe |
| G2B-31 | impl | PASS offline | gate ss-only + PID==Popen | — |
| G2B-32 | ready | READY | — | — |
| G2B-33 | Production | FAIL | `TUNNEL_LISTENER_PID_MISMATCH` (no mongosh) | G2B-34/35 |
| G2B-34 | RCA | CONFIRMED | uguaglianza PID troppo stretta; owner non loggato | G2B-35 |
| G2B-35 | impl | PASS offline | descendant + starttime; foreign real | — |
| G2B-36 | ready | READY_FOR_FOUNDER_REVIEW | — | — |
| G2B-37 | Production | FAIL | gate PASS descendant → **ECONNREFUSED** (mongosh=1) | **questo piano** |

### 2.2 Pattern ricorrente

```
LISTEN osservato → (gate PASS con criteri via via più corretti) → mongosh ECONNREFUSED
processo Popen ancora vivo al cleanup (reason=terminated)
```

Occorrenze: **G2B-22, G2B-29, G2B-37** (G2B-33 fallì *prima* di mongosh per ownership).

### 2.3 Correzioni che hanno risolto A lasciando aperto B

| Correzione | Ha risolto | Ha lasciato / creato |
|------------|------------|----------------------|
| G2B-24 variables→tunnel | race creds durante tunnel | gate ancora con probe TCP |
| G2B-27 LF | CRLF launcher | nulla di nuovo |
| G2B-31 no probe | falso “usable” da connect+close | PID==Popen troppo stretto → G2B-33 |
| G2B-35 descendant | mismatch PID legittimo | ECONNREFUSED **persiste** (G2B-37) |

### 2.4 Contraddizioni residue nel pacchetto

1. Ready/gate: LISTEN = “usable”; mongosh dimostra che non lo è.
2. Cleanup: ownership a **process group**; gate (pre-35) era PID esatto — risolto in 35, ma telemetria ancora incompleta.
3. Integrity pinna `_g2b21e_launcher_lf.sh`, esegue `_g2b22_run_once.sh`.
4. `tcp_ok` bandito dal gate ma ancora nel busy/leftover.
5. `tcp_ready` naming = LISTEN, non TCP.
6. Reason mongosh fail = `ACQUIRE_PARSE_OR_NOT_OK` anche per ECONNREFUSED puro (classificazione debole).

### 2.5 Ipotesi senza conferma definitiva

| ID | Ipotesi | Stato post-G2B-37 |
|----|---------|-------------------|
| H-probe | La sola probe TCP rendeva il tunnel one-shot | **non sufficiente**: G2B-37 senza probe → stesso sintomo |
| H-oneshot-first | Railway chiude/unbind dopo il *primo* client (mongosh) | **non spiega** ECONNREFUSED sul *primo* connect |
| H-listen-not-ready | LISTEN appare prima che l’accept/forwarding sia operativo | **aperta** — più coerente con G2B-37 |
| H-race-drop | Listener cade tra gate e mongosh (<1s) | **aperta** — non misurata (manca snapshot post-fail) |
| H-af | Listener solo IPv6 / non su 127.0.0.1 mentre URI è IPv4 | **aperta** — `ss` line non persistita |
| H-ns | Namespace rete WSL vs processo listener | **aperta** — non strumentata |
| H-stdin | `stdin=DEVNULL` degrada forwarding | **aperta** — mai testata |

---

## 3. Analisi specifica G2B-37

### 3.1 Fatti (da `g2b22_result.json` / REPORT-G2B-37)

| Voce | Valore |
|------|--------|
| Identity | omnia-api / production / MongoDB `687fe570…` · mkOx non selezionato · db `omnia` |
| integrity.ok | true |
| Tunnel attempts | 1 · retry false |
| owned_pid (Popen) | **81** |
| listener_owner_pid | **94** |
| owner_relation | **descendant** |
| tunnel_starttime / owner_starttime | 1486 / 1612 |
| gate ok / reason | true / `TUNNEL_LISTENER_OWNER_DESCENDANT` |
| tcp_probe_used | **false** |
| Gate UTC | `2026-12-05T10:37:43Z` |
| Result UTC | `2026-12-05T10:37:44Z` |
| mongosh | 1× · rc 1 · `ECONNREFUSED 127.0.0.1:27118` |
| cleanup | `terminated` (proc vivo al SIGTERM) |
| Porta post | libera |

### 3.2 Interpretazione PID 81 / 94

| Affermazione | Stato |
|--------------|--------|
| 94 è discendente verificato di 81 (ppid+starttime) | **FATTO** (gate G2B-35) |
| Quindi il listener non era un processo estraneo | **FATTO** (per i criteri del gate) |
| 94 è il processo che fa accept/forward verso Mongo remoto | **NON REGISTRATO** (solo owner del socket LISTEN) |
| Il forwarding era già operativo al gate | **NON DIMOSTRATO** |

### 3.3 Intervallo gate → mongosh

- Timestamp a risoluzione **1 secondo**: 10:37:43 → 10:37:44.
- Gap codice: costruzione `session_eval` + `subprocess.run` — **nessuno sleep** obbligatorio.
- **Non registrato:** monotonic ms precisi; stato listener a T1−ε e a T1+ε.

### 3.4 Indirizzo / famiglia IP / namespace

| Domanda | Evidenza G2B-37 |
|---------|-----------------|
| URI host | `127.0.0.1` (codice) |
| Riga `ss` completa (local address) | **non registrata** |
| IPv4 vs IPv6 vs `*` | **non registrata** |
| Namespace net del PID 94 vs mongosh | **non registrata** |

### 3.5 Persistenza listener / forwarding

| Domanda | Evidenza |
|---------|----------|
| LISTEN al gate | sì |
| LISTEN dopo ECONNREFUSED e **prima** del cleanup | **non registrata** |
| Processo 81 vivo al cleanup | sì (`terminated`) |
| stdout/stderr tunnel | vuoti nello scrub |

### 3.6 Conclusione G2B-37 (onesta)

**Confermato:** ownership gate funziona; mongosh è stato invocato una volta come primo client; ECONNREFUSED su `127.0.0.1:27118`; auth consumata.

**Non confermato:** *perché* il connect è stato rifiutato nonostante LISTEN+owner. Le ipotesi residue (LISTEN≠ready, race drop, AF mismatch, quirk Railway/WSL) richiedono **telemetria** che oggi manca — non un altro tentativo cieco.

---

## 4. Root cause — confermate vs non confermate

### Confermate (codice e/o run storici)

| ID | Root cause | Evidenza |
|----|------------|----------|
| RC1 | Probe TCP connect+close può certificare usable e lasciare il client successivo in ECONNREFUSED | G2B-23/30 + offline oneshot G2B-24 |
| RC2 | `tcp_ready`/LISTEN ≠ tunnel utilizzabile E2E | G2B-22/29/37 |
| RC3 | Gate PID==Popen rifiuta listener su figlio legittimo | G2B-33/34; smentito come “estraneo” da G2B-37 (94 descendant) |
| RC4 | CRLF su launcher spezza l’esecuzione pre-remoto | G2B-26 |
| RC5 | Classificazione errore mongosh troppo grossolana (`ACQUIRE_PARSE_OR_NOT_OK`) | codice L1051–1058 + G2B-37 |
| RC6 | Telemetria insufficiente tra gate e post-fail | assenza ss-line, AF, snapshot post-fail, ms gap |

### Non confermate (aperte)

| ID | Causa candidata | Perché aperta |
|----|-----------------|---------------|
| RC7 | Railway espone LISTEN prima del forwarding accept-ready | coerente G2B-37; non strumentato |
| RC8 | Drop listener <1s post-gate | possibile; manca snapshot |
| RC9 | Mismatch IPv4 URI vs bind IPv6/`::` | possibile; manca ss local address |
| RC10 | Quirk WSL/Railway/stdin | mai isolato |

---

## 5. Matrice problemi → correzioni

| # | Problema | Evidenza | Causa | Correzione proposta | Priorità | File | Test |
|---|----------|----------|-------|---------------------|----------|------|------|
| P1 | ECONNREFUSED post-gate senza dati | G2B-37 | RC6 | Telemetria obbligatoria: riga `ss` (addr), AF, tree ppid breve, monotonic timestamps gate/mongosh/post-fail; snapshot LISTEN **dopo** fail **prima** cleanup | **obbligatoria** | `_g2b22_acquire_once.py` | unit su collector; assert campi in result fake |
| P2 | Reason generica su network fail | G2B-37 | RC5 | Classificare `MONGOSH_ECONNREFUSED` / `MONGOSH_TIMEOUT` / `ACQUIRE_PARSE_OR_NOT_OK` da stderr/rc **prima** del parse JSON | **obbligatoria** | `_g2b22_acquire_once.py` | offline stderr fixtures |
| P3 | Gate non verifica bind vs URI | codice + lacuna 37 | RC9 | In `inspect_local_listener`: parse local address; FAIL se non raggiungibile da `127.0.0.1` (es. solo `::1`) | **obbligatoria** | `_g2b22_acquire_once.py` | mock ss IPv4/IPv6/star |
| P4 | Nessun re-check immediato pre-mongosh | codice | RC2/RC8 | Mini-gate atomico (LISTEN+owner+proc) subito prima di `subprocess.run`; stesso fail-closed; **no** TCP | **obbligatoria** | `_g2b22_acquire_once.py` | race: kill listener tra gate1 e gate2 |
| P5 | Suite offline non copre E2E | G2B-24/35 limitati | — | Harness locale multi-scenario (vedi §7) | **obbligatoria** | nuovo `_g2b38_e2e_offline_suite.py` (+ fixture tunnel) | la suite stessa |
| P6 | `tcp_ok` residuo | codice L823/L1095 | inconsistenza | Busy/leftover **solo** via `ss` (allineamento no-probe policy); documentare | **importante** | `_g2b22_acquire_once.py` | assert nessun `create_connection` nel path pre-mongosh |
| P7 | Naming `tcp_ready` / note G2B-24 | codice | confusione audit | Rinominare campi result (`listen_ready`) + note gate G2B-35 | **importante** | `_g2b22_acquire_once.py` | schema result test |
| P8 | acquire non pinato in EXPECT | G2B-28/36 | drift | Pin SHA acquire in integrity **oppure** sidecar EXPECT esplicito aggiornato ad ogni remediazione | **importante** | `_g2b22_acquire_once.py` (+ report) | integrity fail se mismatch |
| P9 | Pin launcher ≠ run_once | architettura | dual launcher | Pin anche `_g2b22_run_once.sh` SHA; tenere G2B-21 launcher come artefatto storico | **importante** | acquire EXPECT + docs staging | integrity |
| P10 | LISTEN≠forwarding Railway | G2B-37 | RC7 | **Non** reintrodurre probe TCP. Opzioni ammesse: (a) telemetria+classificazione; (b) settle delay **opzionale** env-gated con default 0 e test; (c) diagnostica locale con tunnel mock “listen-late-accept” | **importante** (a obbligatoria; b opzionale) | acquire + suite | mock late-accept / refuse-first |
| P11 | Auth string ancora “G2B-22” | run_once | naming | Lasciare invariata finché non c’è auth Founder di rietichettatura (non blocca RO) | **residuo** | — | — |
| P12 | stdin=DEVNULL | H-stdin | sconosciuta | Solo sperimentazione **locale** mock; non cambiare in Production senza evidenza | **residuo** | — | mock opzionale |

### Soluzione minima complessiva (coordinata)

Un’unica remediazione locale successiva (fase G2B-39 proposta) che implementa **insieme**:

1. P1 + P2 + P3 + P4 (acquire)  
2. P5 (suite E2E offline)  
3. P6 + P7 + P8 + P9 (igiene/coerenza)  
4. P10a (telemetria; **niente** probe)  
5. P10b solo se i test offline dimostrano beneficio e resta fail-closed / zero retry  

Evitare patch isolate (come G2B-31→33→35) che spostano il fallimento senza chiudere il gap LISTEN→connectable.

---

## 6. Piano di implementazione ordinato (fase successiva — non eseguita ora)

| Ordine | Work package | Dipende da | Criterio di accettazione |
|--------|--------------|------------|--------------------------|
| 1 | Schema telemetria + taxonomy errori (P1/P2) | — | result JSON ha campi obbligatori; ECONNREFUSED ≠ PARSE |
| 2 | `inspect_local_listener` + AF/bind (P3) | 1 | IPv6-only → FAIL gate con reason dedicata |
| 3 | Double-check pre-mongosh (P4) | 1–2 | kill listener tra check1/check2 → no mongosh |
| 4 | Rimuovere `tcp_ok` dal path pre-mongosh (P6) + rename (P7) | 1 | grep: nessun `create_connection` prima di mongosh |
| 5 | Pin SHA acquire + run_once (P8/P9) | 4 | integrity FAIL se file drift |
| 6 | Suite offline E2E (P5) | 1–5 | tutti gli scenari §7 PASS |
| 7 | Report G2B-39 READY | 6 | `OFFLINE_E2E_PASS` + lista SHA |

**Fuori scope finché Founder non autorizza:** Railway, tunnel reale, mongosh Production, retry.

### Per ogni modifica — contratto (template)

| Voce | Contenuto atteso in G2B-39 |
|------|----------------------------|
| File | `_g2b22_acquire_once.py`, `_g2b38_e2e_offline_suite.py`, eventualmente `_g2b22_run_once.sh` (solo se pin/commenti) |
| Prima | LISTEN-only; reason grezza; no AF; no post-fail snapshot |
| Dopo | telemetria+taxonomy+AF+recheck; suite rossa/verde |
| Rischi | falsi FAIL su ss parsing; over-strict AF; complessità |
| Compatibilità | stesso argv tunnel; zero retry; mongosh primo client TCP; AGG invariato |
| Test | suite §7 |
| Accettazione | vedi §9 |

**AGG `_g2b22_agg_ro.js`:** **non** modificare in questa remediazione (non è sulla causal chain ECONNREFUSED).

---

## 7. Suite di test offline end-to-end (progetto)

File proposto: `.tmp-v4-build/_g2b38_e2e_offline_suite.py`  
Harness: processi locali (Python `socket` / subprocess) che simulano tunnel+listener; **nessun** Railway.

| ID | Scenario | Aspettativa | STOP sicuro |
|----|----------|-------------|-------------|
| T01 | Tunnel avviato, listener assente | `TUNNEL_NOT_READY` o `TUNNEL_NOT_LISTENING_*` | sì · mongosh=0 |
| T02 | Listener estraneo (foreign PID) | `TUNNEL_LISTENER_FOREIGN_PID` | sì · mongosh=0 |
| T03 | Listener su figlio legittimo | gate PASS · relation descendant | mongosh simulato permesso |
| T04 | Listener termina dopo gate1 prima di gate2 | fail al recheck · mongosh=0 | sì |
| T05 | Listener solo `::1` / IPv6, URI IPv4 | FAIL AF mismatch | sì · mongosh=0 |
| T06 | Namespace/simulazione owner unreadable | FAIL unreadable | sì |
| T07 | Forwarding non pronto: LISTEN senza accept (backlog 0 / non-accepting mock) | classificare; **se** connect del client di test è vietato nel gate, verificare che mongosh-sim riceva refused e reason=`MONGOSH_ECONNREFUSED` | sì · cleanup |
| T08 | ECONNREFUSED su client post-gate | reason dedicata · non PARSE | sì |
| T09 | Timeout client | `MONGOSH_TIMEOUT` | sì |
| T10 | Figlio listener morto, padre vivo | fail ownership/listening | sì |
| T11 | Cleanup incompleto (leftover LISTEN) | `tunnel_left_open` / overall limitato o FAIL | evidenza |
| T12 | Segreti nei log | scrub: nessun URI/password in result | sì |
| T13 | Zero retry | `attempts=1` anche dopo fail | sì |
| T14 | Un solo avvio mongosh-sim | counter=1 | sì |
| T15 | Zero probe TCP di controllo | assert nessun `create_connection` nel gate/ready/recheck | sì |
| T16 | PGID-only senza descent | FAIL `PGID_ONLY_UNPROVEN` | sì |
| T17 | PID reuse (stesso pid, starttime diverso) | FAIL `PID_REUSED` | sì |

### Proprietà **non** dimostrabili offline

| Proprietà | Limite | Metodo non distruttivo senza nuova auth Production |
|-----------|--------|-----------------------------------------------------|
| Forwarding Railway reale verso Mongo `omnia` | richiede rete Railway | **non** disponibile senza auth; mitigare con P1 telemetria sul *prossimo* tentativo autorizzato |
| Comportamento exact CLI `railway connect --tunnel-only` | binario proprietario | eventuale cattura **locale** di `ss`/albero su environment di staging **se** Founder autorizza staging (non Production) — fuori G2B-38 |
| Persistenza tunnel sotto carico Production | live | telemetria post-fail |

---

## 8. Rischi residui e limiti

1. Anche con pacchetto perfetto offline, G2B-37 dimostra che **LISTEN+ownership≠connect success** su Railway Production.
2. Senza telemetria P1, un nuovo tentativo Production rischia di fallire di nuovo **senza** chiudere RC7–RC10.
3. Settle delay (P10b) può mascherare race senza root-cause; va trattato come ultima leva, default off.
4. Parsing `ss` è fragile cross-distro; i test devono fissare fixture di output.
5. WSL + `/mnt/c` introduce latenze I/O; i timestamp a 1s sono insufficienti (serve monotonic).
6. Integrity che non pinna acquire ha permesso drift silenziosi tra G2B-24→35.

---

## 9. File da modificare nella fase successiva (elenco preciso)

| File | Azione prevista |
|------|-----------------|
| `.tmp-v4-build/_g2b22_acquire_once.py` | P1–P4, P6–P9, P10a (e opz. P10b) |
| `.tmp-v4-build/_g2b38_e2e_offline_suite.py` | **nuovo** — suite §7 |
| `.tmp-v4-build/_g2b38_fake_tunnel_helpers.py` | **nuovo** — listener mock (direct/descendant/foreign/oneshot/late/AF) |
| `.tmp-v4-build/_g2b22_run_once.sh` | solo se si aggiunge pin/echo fase; **no** cambio auth senza Founder |
| `.tmp-v4-build/_g2b22_agg_ro.js` | **nessuna** modifica prevista |
| pin/artefatti `/tmp/g2b_mongo_ro_*` | **nessuna** modifica prevista (restano pin) |
| report | `REPORT-G2B-39-…` dopo impl+suite (fase futura) |

**Questa fase G2B-38: zero file di prodotto/ops modificati** (solo questo report + sidecar SHA).

---

## 10. Criteri di accettazione complessivi (pre-Founder)

Il pacchetto post-remediazione è candidabile a review Founder **solo se**:

1. Suite T01–T17 (o equivalente documentato) **PASS**.
2. Nessun `create_connection` / probe TCP in ready, gate, recheck.
3. Zero retry; un solo mongosh nel percorso success e nei fail post-gate.
4. ECONNREFUSED classificato in modo dedicato.
5. Result contiene telemetria: owner PID, relation, starttimes, **local address ss**, timestamps monotonic, snapshot post-fail pre-cleanup.
6. AF mismatch → fail-closed senza mongosh.
7. Integrity pinna SHA di acquire e di `_g2b22_run_once.sh`.
8. AGG SHA invariato (`c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e`).
9. Report G2B-39 dichiara esplicitamente cosa resta **non verificabile offline** (forwarding Railway).
10. Nessuna operazione Production eseguita durante la remediazione.

Solo dopo 1–10 ha senso valutare una **nuova** autorizzazione Founder Production (non G2B-37: già consumata).

---

## 11. Sicurezza (invarianti da preservare)

- Fail-closed su ownership/AF/recheck.
- Mongosh = primo client TCP verso il tunnel.
- Database locked `omnia`.
- No documenti, no write, no dump/restore.
- No stampa credenziali/URI/token.
- Cleanup process group + verifica porta libera.
- Auth Founder tecnica resta gate env (stringa attuale finché non rietichettata).

---

## 12. Sintesi esecutiva per Founder / ChatGPT

Abbiamo smesso di correggere un sintomo alla volta. Il percorso launcher→mongosh è chiaro: i fallimenti Production ricorrenti non sono più “ownership sbagliata” (G2B-37 l’ha passata) ma **LISTEN che non implica connectability**, aggravaati da **telemetria insufficiente** e da una **catena di fix incrementali** che spostavano il punto di rottura.

Piano: un’unica remediazione locale (telemetria + taxonomy + AF + recheck + suite E2E + igiene pin), poi READY. Solo dopo: eventuale nuova auth Production.

**Verdetto finale: REMEDIATION_PLAN_READY**

STOP. Nessuna modifica codice. Nessuna operazione remota. Nessuna Production.

---

## 13. SHA-256 di questo report

Il digest del file è nel sidecar `REPORT-G2B-38-END-TO-END-ANALYSIS-AND-REMEDIATION-PLAN.md.sha256`.

Verifica: `sha256sum -c REPORT-G2B-38-END-TO-END-ANALYSIS-AND-REMEDIATION-PLAN.md.sha256`
