# REPORT — G2B-35 Listener Owner Validation

Data: 2026-12-05  
Autorizzazione: **G2B-35** (locale) · **nessuna** Production  
Baseline: REPORT-G2B-34

## Verdetto

**PASS**

---

## 1. Obiettivo

Correggere il fail-closed del gate: accettare owner = PID tunnel **o** discendente verificato via `/proc` (catena ppid + `starttime`); rifiutare estranei, PGID-only, terminati, reuse, non verificabili. Zero probe TCP.

---

## 2. Modifica

File: `_g2b22_acquire_once.py`

| Funzione | Ruolo |
|----------|--------|
| `read_proc_identity` | pid/ppid/pgrp/`starttime` da `/proc/<pid>/stat` |
| `is_verified_descendant` | walk ppid live fino all’ancestor con starttime coerente |
| `classify_listener_owner` | classificazione fail-closed |
| `inspect_local_listener` | `ss` + estrazione `listener_owner_pid` |
| `pre_mongosh_tunnel_gate` | LISTEN + classify; subito prima di mongosh |

Reason positivi: `TUNNEL_LISTENER_OWNER_DIRECT` · `TUNNEL_LISTENER_OWNER_DESCENDANT`  
Reason negativi: `FOREIGN_PID` · `PGID_ONLY_UNPROVEN` · `OWNER_UNVERIFIABLE` · `OWNER_TERMINATED_OR_UNREADABLE` · `PID_REUSED` · ecc.

Cleanup `kill_owned_tree`: **non** modificato.

---

## 3. File

| File | Azione | SHA prima | SHA dopo |
|------|--------|-----------|----------|
| `_g2b22_acquire_once.py` | modificato | `daa7deacb0188e18b32e37945a6179633950e5872bddd96cb31c528dbda618cd` | `00d1479f8b4414fae1a48b196e2253a2cb9a5b79af916de98ecd7ef984120de8` |
| `_g2b35_listener_owner_offline_test.py` | creato | — | `537e495352babf25163f80941b102400eb0e1ff16c23efc71f1f7d44fe08c3d7` |

Invariati: AGG `c55217c1…` · launcher `9cd2abba…` · pin EXPECT[`agg`].

---

## 4. Test offline (eseguiti)

Comandi:
- `python3 -m py_compile …` → **PY=0**
- `python3 _g2b35_listener_owner_offline_test.py` → **TEST=0** · `G2B35_OFFLINE PASS`

| # | Caso | Atteso | Effettivo | ok |
|---|------|--------|-----------|-----|
| 1 | PID diretto | DIRECT PASS | DIRECT | sì |
| 2 | Figlio legittimo | DESCENDANT PASS | owner≠parent | sì |
| 3 | Discendente più profondo | DESCENDANT PASS | sì | sì |
| 4 | **Processo estraneo (reale)** | FOREIGN FAIL | foreign_pid=29 vs tunnel=31 | sì |
| 5 | Stesso PGID senza discendenza | PGID_ONLY FAIL | sì | sì |
| 6 | Owner terminato | TERMINATED FAIL | sì | sì |
| 7 | PID riutilizzato | PID_REUSED FAIL | sì | sì |
| 8 | /proc non leggibile | EXITED/unreadable FAIL | sì | sì |
| 9 | ss fallito | INSPECTION_FAILED | sì | sì |
| 10 | Owner PID mancante | UNVERIFIABLE FAIL | sì | sì |
| 11 | Cleanup gruppo | cleaned + porta libera | sì | sì |
| 12 | Zero `create_connection` | 0 chiamate + source clean | sì | sì |

Il caso **foreign_process** usa due processi reali distinti (listener estraneo + sessione tunnel idle), non un mock del percorso di successo.

---

## 5. Controlli finali

| Controllo | Esito |
|-----------|--------|
| Sintassi Python | PASS |
| Suite offline completa | PASS |
| Nessuna probe TCP nel gate | PASS |
| Nessun retry introdotto | PASS |
| AGG / launcher / pin remoti | invariati |
| Codice operativo usa `classify_listener_owner` | PASS |

Railway / tunnel remoto / mongosh / Mongo / Production: **non** eseguiti.

---

## 6. Verdetto

Tutti i test obbligatori superati.

**PASS**

STOP. G2B-35 non autorizza Production.
