# REPORT — G2B-31 Non-Destructive Pre-Mongosh Tunnel Gate

Data: 2026-12-05  
Autorizzazione: **G2B-31** (locale) · **nessuna** Railway / Production  
Baseline RCA: REPORT-G2B-30 (`ROOT_CAUSE_PARTIALLY_CONFIRMED`)

## Verdetto

**PASS**

---

## 1. Diagnosi affrontata

G2B-29: `TUNNEL_USABLE_PRE_MONGOSH` dopo `tcp_ok` (connect+close), poi mongosh `ECONNREFUSED`.  
La probe attiva poteva alterare/consumare il listener e certificava una usability non holding.

---

## 2. Modifica applicata

File: `_g2b22_acquire_once.py`

| Elemento | Prima | Dopo (G2B-31) |
|----------|-------|----------------|
| `pre_mongosh_tunnel_gate` | `tcp_ok` connect+close | `inspect_local_listener` via `ss` only |
| Esito positivo | `TUNNEL_USABLE_PRE_MONGOSH` | `TUNNEL_PROCESS_ALIVE_AND_LISTENING_PRE_MONGOSH` |
| Fail processi morto | `TUNNEL_EXITED_BEFORE_MONGOSH` | invariato |
| Fail no LISTEN | `TUNNEL_LOST…` (via tcp) | `TUNNEL_NOT_LISTENING_BEFORE_MONGOSH` |
| Fail ispezione | — | `TUNNEL_LISTENER_INSPECTION_FAILED` (fail-closed) |
| Fail pid mismatch | — | `TUNNEL_LISTENER_PID_MISMATCH` se `ss` espone altro pid |
| Ready loop | `tcp_ok` attivo | solo `port_listening` (LISTEN, no connect) |
| Campo evidenza | `tcp_ok` | `listening`, `pid_match`, `tcp_probe_used=false` |

`tcp_ok()` resta nel modulo come legacy **non** usato da gate né ready.

Gate resta **immediatamente** prima di mongosh. Nessun retry, nessuna attesa extra, nessuna connect di prova.

---

## 3. File modificati / creati

| File | Azione |
|------|--------|
| `_g2b22_acquire_once.py` | modificato |
| `_g2b31_nondestructive_gate_offline_test.py` | creato |
| `g2b31_offline_result.json` | artefatto test |
| questo report | creato |

**Non modificati:** AGG, launcher `_g2b22_run_once.sh`, tunnel_lib, pin EXPECT[`agg`], configurazioni remote.

---

## 4. Test offline (eseguiti)

Comando:
`python3 .tmp-v4-build/_g2b31_nondestructive_gate_offline_test.py`  
`python3 -m py_compile` acquire + test → RC 0  
**TEST_RC=0** · `G2B31_OFFLINE PASS`

| Scenario | Esito | connect durante gate | Note |
|----------|-------|----------------------|------|
| process_exited | PASS | 0 | `TUNNEL_EXITED_BEFORE_MONGOSH` |
| listener_absent | PASS | 0 | `TUNNEL_NOT_LISTENING_BEFORE_MONGOSH` |
| alive_and_listening | PASS | 0 | reason positivo G2B-31; mongosh solo simulato |
| probe_then_second_connect_fails | PASS | 0 | gate PASS; **primo** client post-gate OK; secondo FAIL |
| inspection_error_fail_closed | PASS | 0 | `TUNNEL_LISTENER_INSPECTION_FAILED` |
| static_gate_no_tcp_probe | PASS | — | nessun `tcp_ok(` / `create_connection(` nel gate |
| agg_pin_unchanged | PASS | — | `c55217c1…` |

Prova assenza connect di controllo: `unittest.mock` su `socket.create_connection` solleva se chiamato; `connect_calls_during_gate=0` in tutti gli scenari gate; `tcp_probe_used=false`.

Railway / mongosh reale / MongoDB: **non** invocati.

---

## 5. SHA-256

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `daa7deacb0188e18b32e37945a6179633950e5872bddd96cb31c528dbda618cd` |
| `_g2b31_nondestructive_gate_offline_test.py` | `f28a47e7eecfca4e3140badcd5821c3ddbf3f71be1d225d77e3833c53ae52bd7` |
| `_g2b22_agg_ro.js` (invariato) | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| `_g2b22_run_once.sh` (invariato) | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |

---

## 6. Integrità esclusi / auth invariata

- EXPECT[`agg`] invariato; AGG SHA invariato; launcher LF SHA invariato.  
- `require_auth` / gate env: non toccati.  
- Cleanup `kill_owned_tree` / `finally`: invariati nel flusso errore gate.

---

## 7. Limitazioni residue

- LISTEN + processo vivo ≠ prova di forwarding Mongo end-to-end (dichiarato esplicitamente dal nuovo reason).  
- Comportamento Railway Production non ri-testato (vietato in G2B-31).  
- Richiede **nuova** auth Founder per qualsiasi tentativo Production.

---

## 8. Criteri

| Criterio | Stato |
|----------|--------|
| Nessuna probe TCP nel gate | sì |
| mongosh primo client TCP (nel design ready+gate) | sì |
| Test offline obbligatori PASS | sì |
| Perimetro file rispettato | sì |
| Nessuna Production | sì |

**Verdetto finale: PASS**

STOP.
