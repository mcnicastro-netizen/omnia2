# REPORT — G2B-32 Local Package Coherence (post G2B-31)

Data: 2026-12-05  
Mandato: verifica locale coerenza pacchetto · **sola lettura** · **nessuna** Production  
Riferimento implementazione: REPORT-G2B-31 · acquire atteso `daa7deac…`

## Verdetto

**READY_FOR_FOUNDER_REVIEW**

(Nessuna acquisizione autorizzata. Nessuna auth Founder consumata da questo step.)

---

## 1. Catena effettiva di esecuzione

```
_g2b22_run_once.sh                    (ingresso consigliato)
  └─ python3 _g2b22_acquire_once.py   ← SHA G2B-31 daa7deac…
       ├─ integrity() pin:
       │     _g2b21e_launcher_lf.sh     EXPECT["launcher"]
       │     _g2b21_remote_tunnel_diag.py
       │     /tmp/g2b_mongo_ro_run_v5_1_8.sh
       │     /tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py  (pin only; connect inline)
       │     _g2b22_agg_ro.js
       │     scrub + railway CLI
       ├─ variables → connect --tunnel-only (1×)
       ├─ pre_mongosh_tunnel_gate()     ← G2B-31 non distruttivo
       └─ mongosh + load(AGG)           ← primo client TCP del tunnel
```

`run_once.sh` L6: `SCRIPT=…/_g2b22_acquire_once.py` — path diretto, senza pin SHA su acquire (coerente con G2B-28).

---

## 2. SHA-256 calcolati

| File | SHA-256 | Ruolo |
|------|---------|-------|
| `_g2b22_run_once.sh` | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` | launcher LF |
| `_g2b22_acquire_once.py` | `daa7deacb0188e18b32e37945a6179633950e5872bddd96cb31c528dbda618cd` | **G2B-31** |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` | AGG |
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` | EXPECT launcher |
| diag | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | EXPECT diag |
| runner | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | EXPECT runner |
| tunnel_lib | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | EXPECT tunnel_lib |
| `_g2b31_…_offline_test.py` | `f28a47e7eecfca4e3140badcd5821c3ddbf3f71be1d225d77e3833c53ae52bd7` | test offline |

Comando: `sha256sum …` (WSL) · exit 0.

---

## 3. Pin operativi vs riferimenti documentali

| Controllo | Natura | Atteso | Effettivo | Esito |
|-----------|--------|--------|-----------|-------|
| EXPECT[`launcher`] → `_g2b21e_launcher_lf.sh` | operativo | `69b0823a…` | `69b0823a…` | **PASS** |
| EXPECT[`diag`] | operativo | `447e50ac…` | `447e50ac…` | **PASS** |
| EXPECT[`runner`] | operativo | `6047fe32…` | `6047fe32…` | **PASS** |
| EXPECT[`tunnel_lib`] | operativo | `9a0ce3c8…` | `9a0ce3c8…` | **PASS** |
| EXPECT[`agg`] | operativo | `c55217c1…` | `c55217c1…` | **PASS** |
| Pin SHA su `_g2b22_acquire_once.py` | **assente** | — | `daa7deac…` su disco | **PASS** (nessun pin da aggiornare) |
| SHA acquire `929f53a…` (pre-G2B-31) | solo report storici | — | non in EXPECT | **PASS** (documentale, non bloccante) |

---

## 4. Verifiche richieste (dettaglio)

### 4.1 Catena launcher → acquire → runner/tunnel → AGG

| Esito | **PASS** |
| File | `run_once.sh` L6–28; acquire `EXPECT` L37–45; connect inline; `load(AGG)` L875 |
| Evidenza | path SCRIPT esplicito; tunnel_lib solo integrity |

### 4.2 Pin / vecchio SHA acquire

| Esito | **PASS** |
| Evidenza | nessun confronto operativo su SHA acquire; `929f53a…` solo in REPORT-G2B-24…29 |

### 4.3 Acquire = versione G2B-31

| Esito | **PASS** |
| SHA | `daa7deacb0188e18b32e37945a6179633950e5872bddd96cb31c528dbda618cd` |
| Match report G2B-31 | sì |

### 4.4 Gate G2B-31 subito prima di mongosh

| Esito | **PASS** |
| Funzione | `pre_mongosh_tunnel_gate` L189–242; invocazione L824; mongosh L878 |
| Reason positivo | `TUNNEL_PROCESS_ALIVE_AND_LISTENING_PRE_MONGOSH` |
| Fail → no mongosh | L845–868 `mongosh_invoked=False` |

### 4.5 Nessuna probe TCP nel gate

| Esito | **PASS** |
| Evidenza | gate usa `inspect_local_listener` / `ss`; `tcp_probe_used=False`; nessun `create_connection(` nel corpo gate |
| Test | offline `connect_calls_during_gate=0` |
| Nota residua | `tcp_ok` resta legacy; usato solo in precondizione `LOCAL_PORT_BUSY` (L676, pre-tunnel) e check leftover post-cleanup (L945) — **non** nel gate né nel ready loop G2B-31 |

### 4.6 Nessun retry / singolo tentativo

| Esito | **PASS** |
| Evidenza | `attempts: 1`, `retry: False` L755; un `Popen` connect; un `mongosh`; fail-closed senza riciclo |

### 4.7 Sintassi e test offline (no runner operativo)

| Controllo | Comando | Exit | Esito |
|-----------|---------|------|-------|
| bash -n launcher | `bash -n _g2b22_run_once.sh` | 0 | **PASS** |
| py_compile acquire | `python3 -m py_compile _g2b22_acquire_once.py` | 0 | **PASS** |
| offline G2B-31 | `python3 _g2b31_nondestructive_gate_offline_test.py` | 0 | **PASS** (`G2B31_OFFLINE PASS`) |

Railway / tunnel remoto / mongosh reale / acquisizione: **non eseguiti**.

---

## 5. Residui non bloccanti

| Voce | Impatto |
|------|---------|
| Report pre-G2B-31 citano SHA acquire `929f53a…` | documentale |
| `tcp_ok` legacy ancora nel file (LOCAL_PORT_BUSY / leftover) | fuori gate; non invalida G2B-31 |
| Bootstrap LF-rewrite | non percorso consigliato |
| LISTEN ≠ raggiungibilità Mongo | già dichiarato in G2B-31; verifica = mongosh in eventuale run futuro |

Nessun blocco concreto che richieda correzione prima di una **valutazione** Founder.

---

## 6. Criteri READY_FOR_FOUNDER_REVIEW

| Criterio | Stato |
|----------|--------|
| Catena senza ambiguità | sì |
| Pin coerenti | sì |
| Acquire = G2B-31 | sì |
| Gate + test offline coerenti | sì |
| No retry / percorsi multi-tentativo | sì |
| Nessuna operazione remota in questo step | sì |

**Verdetto finale: READY_FOR_FOUNDER_REVIEW**

STOP. Nessuna Production. Nessuna richiesta/consumo auth Founder in questo passaggio.
