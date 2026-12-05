# REPORT — G2B-39 Coordinated Local Remediation

Data verifica UTC: **2026-12-05T11:02:37Z**  
Autorizzazione: `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE LOCALE — G2B-39`  
Riferimento G2B-38: `4eb8ae35a5493eb3955fb48250fba34e37e255734a96111cbcc0979ddbc51259`  
Ambito: **solo** implementazione locale + suite offline · **nessuna** Production / Railway / mongosh reale / MongoDB

## Verdetto finale

**G2B39_PASS_WITH_LIMITATIONS**

Tutte le correzioni obbligatorie P1–P10a e i test T01–T17 risultano PASS.  
I limiti residui sono quelli **non dimostrabili offline** (forwarding Railway, CLI proprietaria, persistenza Production) — dichiarati in §7.12.  
P10b (settle delay) **non** implementato (nessun beneficio offline dimostrato; default resta assente).  
P11/P12 rispettati come no-op intenzionali.

Candidabile a **review Founder**. Non è un’autorizzazione Production.

---

## 7.1 Riepilogo esecutivo

| Voce | Stato |
|------|--------|
| Risultato complessivo | remediazione locale coordinata completata |
| Suite T01–T17 | **17/17 PASS** |
| Probe TCP in ready/gate/recheck | **assente** (`create_connection` non presente in acquire) |
| Retry | **zero** |
| AGG / pin `/tmp/g2b_mongo_ro_*` | **invariati** |
| Production / Railway | **non eseguiti** |
| Problemi risolti | telemetria, taxonomy, AF gate, recheck atomico, no-probe busy/leftover, pin SHA one-way, suite E2E |
| Parziali | P10b non introdotto; T07 classifica TIMEOUT (non REFUSED) su backlog=0 — comunque network≠parse |
| Limiti residui | forwarding Railway reale non dimostrabile offline |
| Review Founder | **sì, candidabile** |

---

## 7.2 Modifiche effettive

| File | Azione | Motivazione | SHA-256 prima | SHA-256 dopo |
|------|--------|-------------|---------------|--------------|
| `_g2b22_acquire_once.py` | modificato | P1–P10a, P6–P9 | `00d1479f8b4414fae1a48b196e2253a2cb9a5b79af916de98ecd7ef984120de8` | `a93257b52cd293b0be22b5b6cd5dd0c1192a1e404028cdd8af362ee70237cd0f` |
| `_g2b22_run_once.sh` | pin/echo only | P8 EXPECTED_ACQUIRE_SHA + echo SHA; auth string **invariata** | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` | `ba6acba43fc96906aa39fcb012bc0b83d4871123d6d0ed2fcea81b5861d5421a` |
| `_g2b38_e2e_offline_suite.py` | **nuovo** | P5 T01–T17 | — | `c78a92cc4025856a65b01721b1e377c3b1f4072042023a869fc1d63fbf844edf` |
| `_g2b38_fake_tunnel_helpers.py` | **nuovo** | mock listener/AF/client | — | `41cc36e052d5606d2b788ccf66dfcf06e23941c1f25d842f91629f515626b557` |
| `_g2b22_agg_ro.js` | **non modificato** | intoccabile | `c55217c1…` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |

### Descrizione acquire (sintesi)

- Telemetria: `ss_line`, `local_address`, `address_family`, `proc_tree`/`owner_tree`, `monotonic_ms`, `listener_snapshot` post-fail pre-cleanup.
- Taxonomy: `classify_mongosh_failure` → `MONGOSH_ECONNREFUSED` / `MONGOSH_TIMEOUT` / `ACQUIRE_PARSE_OR_NOT_OK` (rete prima del parse).
- AF: fail-closed `TUNNEL_LISTENER_AF_MISMATCH` / `_UNVERIFIABLE` vs URI `127.0.0.1`.
- Recheck: `pre_mongosh_tunnel_recheck` immediatamente prima di mongosh.
- `tcp_ok` deprecato (raise se chiamato); busy/leftover solo `ss`.
- Naming: `listen_ready` (+ alias deprecato `tcp_ready`).
- Integrity: pin **stabile** di `run_once` (esclude riga `EXPECTED_ACQUIRE_SHA`); self-pin acquire in launcher.

### run_once

- Aggiunto check `EXPECTED_ACQUIRE_SHA` (exit 92 su mismatch).
- Echo `G2B39_ACQUIRE_SHA=…`.
- Stringa `G2B22_LIVE_AUTH` **invariata** (P11).

---

## 7.3 Matrice P1–P12

| ID | Stato | Implementazione | Test | Evidenza / limiti |
|----|-------|-----------------|------|-------------------|
| P1 | **PASS** | `listener_snapshot`, campi gate, monotonic, post-fail pre-cleanup | T01–T11, suite result | snapshot in result path fail |
| P2 | **PASS** | `classify_mongosh_failure` prima del parse | T08, T09 (+ fixture parse) | rete ≠ PARSE |
| P3 | **PASS** | `parse_ss_local_address` + AF in gate | T05 + AF matrix in suite JSON | `::1` → AF_MISMATCH |
| P4 | **PASS** | `pre_mongosh_tunnel_recheck` | T04 | gate2 fail → mongosh_sim=0 |
| P5 | **PASS** | suite + helpers | T01–T17 | `g2b39_e2e_result.json` 17/17 |
| P6 | **PASS** | busy/leftover solo `ss`; `tcp_ok` forbidden | T15 | no `create_connection` |
| P7 | **PASS** | `listen_ready` + note G2B-39; `listen_means_connectivity=false` | T15/schema | alias `tcp_ready` deprecato |
| P8 | **PASS** | `EXPECTED_ACQUIRE_SHA` in run_once | verify mismatch | one-way; evita circolarità |
| P9 | **PASS** | `EXPECT["run_once"]` via `sha_run_once_stable` | mismatch detect | stable hash esclude riga pin |
| P10a | **PASS** | telemetria+classificazione; no probe | T07/T08 | — |
| P10b | **NOT_IMPLEMENTED** | settle delay non introdotto | — | nessun beneficio offline dimostrato |
| P11 | **PASS** (no-op) | auth string invariata | diff run_once auth | intenzionale |
| P12 | **PASS** (no-op) | `stdin=DEVNULL` invariato | codice Popen | intenzionale |

---

## 7.4 Risultati T01–T17

Fonte: `.tmp-v4-build/g2b39_e2e_result.json` / `/tmp/g2b39-e2e-offline/g2b39_e2e_result.json`

| ID | Scenario | Esito | Reason | mongosh_sim | retry | Cleanup / note |
|----|----------|-------|--------|-------------|-------|----------------|
| T01 | no listener | PASS | `TUNNEL_NOT_LISTENING_BEFORE_MONGOSH` | 0 | 0 | STOP |
| T02 | foreign PID | PASS | `TUNNEL_LISTENER_FOREIGN_PID` | 0 | 0 | STOP |
| T03 | descendant | PASS | `TUNNEL_LISTENER_OWNER_DESCENDANT` | 1* | 0 | *permesso simulato |
| T04 | die between gates | PASS | recheck `TUNNEL_NOT_LISTENING_*` | 0 | 0 | STOP |
| T05 | IPv6 `::1` | PASS | `TUNNEL_LISTENER_AF_MISMATCH` | 0 | 0 | STOP |
| T06 | owner unreadable | PASS | `…TERMINATED_OR_UNREADABLE` | 0 | 0 | STOP |
| T07 | LISTEN no-accept | PASS | `MONGOSH_TIMEOUT` (client fuori gate) | 1 | 0 | cleanup; **non** prova Railway |
| T08 | ECONNREFUSED class | PASS | `MONGOSH_ECONNREFUSED` | 1 | 0 | ≠ PARSE |
| T09 | timeout class | PASS | `MONGOSH_TIMEOUT` | 1 | 0 | ≠ PARSE |
| T10 | child dead | PASS | `TUNNEL_NOT_LISTENING_*` | 0 | 0 | STOP |
| T11 | leftover LISTEN | PASS | `tunnel_left_open` | 0 | 0 | evidenza |
| T12 | scrub secrets | PASS | `SCRUB_OK` | 0 | 0 | no URI in result |
| T13 | zero retry | PASS | attempts=1 | 0 | 0 | strutturale |
| T14 | single mongosh | PASS | count=1 | 1 | 0 | argv unico |
| T15 | no TCP probe | PASS | `NO_TCP_PROBE` | 0 | 0 | hits=[] |
| T16 | PGID-only | PASS | `…PGID_ONLY_UNPROVEN` | 0 | 0 | STOP |
| T17 | PID reuse | PASS | `TUNNEL_LISTENER_PID_REUSED` | 0 | 0 | STOP |

\* T03: “mongosh_sim=1” indica che il gate consentirebbe l’avvio; nessun mongosh reale eseguito.

---

## 7.5 Telemetria

Campi obbligatori nei gate/result:

- `listener_owner_pid`, `owner_relation`, `tunnel_starttime` / `owner_starttime`
- `ss_line`, `local_address`, `address_family`, `ipv4_loopback_compatible`
- `monotonic_ms` / `gate1_monotonic_ms` / `gate2_monotonic_ms` / `mongosh_*_monotonic_ms`
- `proc_tree` / `owner_tree`
- `post_fail_snapshot` **prima** di `kill_owned_tree` sui path di fail
- `listen_means_connectivity: false` ovunque rilevante

Esempi (anonimizzati / offline):

**Gate PASS (T03-like):** reason=`TUNNEL_LISTENER_OWNER_DESCENDANT`, relation=`descendant`, AF ipv4 compatible.

**Fail pre-mongosh (T05):** reason=`TUNNEL_LISTENER_AF_MISMATCH`, addr=`::1`, mongosh_invoked=false.

**Fail post-gate (classificazione):** reason=`MONGOSH_ECONNREFUSED` con `classification.network_failure=true` e senza parse JSON.

---

## 7.6 Classificazione errori

| Fixture | stderr/rc | Reason | network | parse |
|---------|-----------|--------|---------|-------|
| ECONNREFUSED | `MongoNetworkError: connect ECONNREFUSED…` | `MONGOSH_ECONNREFUSED` | sì | no |
| Timeout | `connection timed out` | `MONGOSH_TIMEOUT` | sì | no |
| JSON invalido | stdout non-JSON, stderr vuoto | `ACQUIRE_PARSE_OR_NOT_OK` | no | sì |

Regola: se `network_failure`, **non** si interpreta stdout come payload acquisizione.

---

## 7.7 Verifica famiglia IP

| Bind | Compatible con URI `127.0.0.1` | Esito gate |
|------|-------------------------------|------------|
| `127.0.0.1` | sì | può procedere (se owner ok) |
| `0.0.0.0` | sì | idem |
| `*` | sì | idem |
| `::` (wildcard) | sì (dual-stack assumed) | idem |
| `::1` | **no** | `TUNNEL_LISTENER_AF_MISMATCH` |
| unparseable | unverifiable | `TUNNEL_LISTENER_AF_UNVERIFIABLE` |

T05: listener reale solo `::1` → FAIL AF, mongosh=0.

---

## 7.8 Verifica recheck

T04: gate1 PASS (direct) → kill listener → gate2 FAIL `TUNNEL_NOT_LISTENING_BEFORE_MONGOSH` → **mongosh_sim=0**.

Il secondo gate è nel percorso operativo (`pre_mongosh_tunnel_recheck` in `main`).

---

## 7.9 Policy no-probe

| Controllo | Esito |
|-----------|--------|
| `create_connection` in acquire | **assente** (grep count 0) |
| `tcp_ok(` chiamate | **assenti** (funzione raise `tcp_ok_forbidden_in_g2b39_path`) |
| T15 | PASS |
| Ready / gate / recheck | solo `ss` + `/proc` |

`tcp_ok` resta definito solo per far fallire eventuali usi accidentali e per documentare il divieto.

---

## 7.10 Integrità

| Artefatto | SHA-256 | Note |
|-----------|---------|------|
| `_g2b22_acquire_once.py` | `a93257b52cd293b0be22b5b6cd5dd0c1192a1e404028cdd8af362ee70237cd0f` | pin in run_once |
| `_g2b22_run_once.sh` (full file) | `ba6acba43fc96906aa39fcb012bc0b83d4871123d6d0ed2fcea81b5861d5421a` | — |
| run_once **stable** (EXPECT) | `aa57b56427a0710ecb9b505a65e06770377118185c5c275f39ce0795b3129f94` | esclude riga EXPECTED_ACQUIRE_SHA |
| AGG | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` | **invariato** vs atteso |
| scrub `/tmp/...scrub...` | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | invariato |
| tunnel_lib | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | invariato |
| runner | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | invariato |

Mismatch test: `EXPECT["run_once"]="0"*64` → detect FAIL; ripristino → OK.  
Acquire pin: `EXPECTED_ACQUIRE_SHA` == sha256(acquire) → True.

**Architettura anti-circolare:** acquire pinna lo stable-hash di run_once; run_once pinna lo sha pieno di acquire. Aggiornare la riga pin in run_once **non** invalida lo stable-hash.

---

## 7.11 Perimetro

### Modificati/creati (autorizzati)

1. `_g2b22_acquire_once.py`
2. `_g2b22_run_once.sh` (solo pin/echo)
3. `_g2b38_e2e_offline_suite.py`
4. `_g2b38_fake_tunnel_helpers.py`
5. questo report (+ sidecar `.sha256`)
6. artefatto suite `g2b39_e2e_result.json` (output test)

### Conferme

- AGG **intoccato**
- pin `/tmp/g2b_mongo_ro_*` **intoccati** (SHA confrontati pre/post)
- launcher storico `_g2b21e_launcher_lf.sh` **intoccato**
- Script temporanei di patch G2B-39 **rimossi** dopo l’uso (non fanno parte del pacchetto)

---

## 7.12 Limiti non verificabili offline

| Proprietà | Stato |
|-----------|--------|
| Forwarding Railway reale verso Mongo `omnia` | **non dimostrato** — richiede nuova auth Founder + telemetria P1 |
| Comportamento esatto `railway connect --tunnel-only` | **non dimostrato** |
| Persistenza tunnel sotto carico Production | **non dimostrato** |

La suite **non** afferma queste proprietà. LISTEN ≠ connectivity resta esplicito nel codice e nei result.

---

## 7.13 Sicurezza

Durante G2B-39 **non** sono stati eseguiti:

- comandi Railway live / tunnel remoti
- mongosh reale verso Production
- query/acquisizioni MongoDB Production
- deploy
- retry
- modifiche alla stringa di autorizzazione
- modifiche AGG o pin `/tmp/g2b_mongo_ro_*`

Controlli eseguiti: `py_compile`, `bash -n` (run_once), suite offline T01–T17, verify pin mismatch, sha256sum.

---

## 7.14 Verdetto

**G2B39_PASS_WITH_LIMITATIONS**

Motivo del qualificatore: limiti strutturali offline su Railway/Production (obbligatori da dichiarare) e P10b non adottato; tutte le acceptance locali obbligatorie soddisfatte.

Data/ora verifica: **2026-12-05T11:02:37Z**

### SHA-256 di questo report

Vedere sidecar `REPORT-G2B-39-COORDINATED-LOCAL-REMEDIATION.md.sha256`.

---

**STOP G2B-39. NESSUNA OPERAZIONE PRODUCTION. ATTENDERE REVIEW FOUNDER.**
