# REPORT — G2B-36 Final Package Readiness (post G2B-35)

Data: 2026-12-05  
Mandato: verifica coerenza operativa · **sola lettura** · **nessuna** Production  
Riferimento: REPORT-G2B-35

## Verdetto

**READY_FOR_FOUNDER_REVIEW**

Nessuna acquisizione autorizzata. Nessuna auth Founder consumata da questo step.

---

## 1. Catena effettiva

```
_g2b22_run_once.sh
  SCRIPT → _g2b22_acquire_once.py          ← SHA G2B-35 00d1479f…
    integrity() pin EXPECT (launcher G2B-21, diag, runner, tunnel_lib, AGG, …)
    railway variables → connect --tunnel-only (1×, inline)
    pre_mongosh_tunnel_gate()              ← classify_listener_owner / G2B-35
      (fail → mongosh_invoked=false, return)
    mongosh + load(_g2b22_agg_ro.js)       ← primo client TCP
```

Dimostrazione launcher→acquire aggiornato: `run_once.sh` L6  
`SCRIPT="${STAGING}/_g2b22_acquire_once.py"` e SHA disco = G2B-35.

Gate subito prima di mongosh: L971–1018 poi L1020–1028.

---

## 2. SHA componenti

| Componente | SHA-256 | Match atteso |
|------------|---------|--------------|
| REPORT-G2B-35 | `c225c47fdc9f25976267cdbf584831e23229ee214c4fc59c8ac82746c571ecaa` | sì |
| `_g2b22_acquire_once.py` | `00d1479f8b4414fae1a48b196e2253a2cb9a5b79af916de98ecd7ef984120de8` | G2B-35 sì |
| `_g2b22_run_once.sh` | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` | invariato |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` | EXPECT agg |
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` | EXPECT launcher |
| diag | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | EXPECT |
| runner | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | EXPECT |
| tunnel_lib | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | EXPECT |
| test G2B-35 | `537e495352babf25163f80941b102400eb0e1ff16c23efc71f1f7d44fe08c3d7` | report G2B-35 |

Comando `sha256sum …` · exit 0.

---

## 3. Pin operativi vs documentali

| Voce | Natura | Esito |
|------|--------|-------|
| EXPECT launcher/diag/runner/tunnel_lib/agg (+ scrub/cli) | **operativo** in `integrity()` | PASS (SHA file = EXPECT) |
| SHA di `_g2b22_acquire_once.py` | **non pinato** | path diretto da run_once; versione = G2B-35 su disco |
| SHA acquire pre-G2B-35 (`daa7deac…` era G2B-31) | documentale nei report precedenti | non bloccante |

---

## 4. Invarianti di sicurezza

| Verifica | Esito | Evidenza |
|----------|-------|----------|
| Gate G2B-35 eseguito prima di mongosh | PASS | L971 → fail return L1018; mongosh L1028 |
| Nessuna probe TCP nel gate | PASS | `classify_listener_owner` / `ss` / `/proc`; `tcp_probe_used=False`; nessun `create_connection(` nel gate |
| Nessun retry / singolo tentativo | PASS | `attempts:1`, `retry:False` |
| AGG / launcher / tunnel_lib non modificati post-G2B-35 | PASS | SHA invariati |
| File modificati rispetto a G2B-35 | **nessuno** | sola verifica |

Residuo non bloccante: `tcp_ok` legacy ancora in `LOCAL_PORT_BUSY` (L823) e leftover post-cleanup (L1095) — fuori dal gate.

---

## 5. Controllo specifico `foreign_process`

Codice test L232–258:

1. `foreign = spawn_direct_listener(port)` — processo reale che possiede il LISTEN  
2. `tunnel = spawn_idle_session()` — processo tunnel reale **senza** bind  
3. `pre_mongosh_tunnel_gate(tunnel, port)` — classificazione reale via `ss` + `/proc`  
4. Assert: `TUNNEL_LISTENER_FOREIGN_PID`, `listener_owner_pid == foreign.pid ≠ tunnel.pid`

**Non** mocka `classify_listener_owner` per forzare FAIL.  
Mock di `create_connection` solo come *trap* (deve restare a 0 chiamate).

Riesecuzione G2B-36: foreign_pid=37, tunnel_pid=39 → FOREIGN · ok.

### Altri invarianti richiesti

| Tema | Esito |
|------|-------|
| ppid + starttime letti/confrontati | PASS — `read_proc_identity` / `is_verified_descendant` |
| Non verificabile rifiutato | PASS — `OWNER_UNVERIFIABLE` / inspection failed |
| PID reuse non riconosciuto come originario | PASS — `PID_REUSED` (starttime diverge) |
| Cleanup gruppo | PASS — `kill_owned_tree` invariato; test cleanup porta libera |

---

## 6. Test offline / sintassi (rieseguiti)

| Controllo | Exit |
|-----------|------|
| `bash -n _g2b22_run_once.sh` | **0** |
| `python3 -m py_compile _g2b22_acquire_once.py` | **0** |
| `python3 _g2b35_listener_owner_offline_test.py` | **0** (`G2B35_OFFLINE PASS`) |

Railway / tunnel remoto / mongosh / Mongo / Production: **non** avviati.

---

## 7. Criteri READY_FOR_FOUNDER_REVIEW

| Criterio | Stato |
|----------|--------|
| Catena senza ambiguità | sì |
| Acquire = G2B-35 sul path launcher | sì |
| Gate nuovo prima di mongosh | sì |
| Pin coerenti | sì |
| Test offline + foreign reale | sì |
| No retry / no remote in questo step | sì |

**Verdetto finale: READY_FOR_FOUNDER_REVIEW**

STOP. Nessuna Production anticipata.
