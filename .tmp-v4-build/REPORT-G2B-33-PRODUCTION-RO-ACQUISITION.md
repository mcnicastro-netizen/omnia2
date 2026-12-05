# REPORT — G2B-33 Production Read-Only Acquisition

Data: 2026-12-05  
Autorizzazione Founder: **G2B-33** (**CONSUMATA**)  
Pacchetto: G2B-32 READY · acquire G2B-31 · gate non distruttivo · launcher LF G2B-27

## Verdetto

**FAIL**

Classificazione errore: **gate pre-mongosh fail-closed** — `TUNNEL_LISTENER_PID_MISMATCH`.  
mongosh **non** invocato. Aggregazioni **non** eseguite. Nessun retry.

---

## 1. Controlli preliminari

| Controllo | Esito | Evidenza |
|-----------|-------|----------|
| Report G2B-32 SHA | PASS | `681f198b69c42c8c4ed2c533ffcc4a7cdecd8c7945e82fc3114f506551ca0ae8` |
| acquire = G2B-31 | PASS | `daa7deacb0188e18b32e37945a6179633950e5872bddd96cb31c528dbda618cd` |
| launcher LF | PASS | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |
| AGG | PASS | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| EXPECT launcher G2B-21 | PASS | `69b0823a…` |
| `bash -n` launcher | PASS | RC 0 |
| Porta 27118 pre | PASS | libera |
| G2B-33 non già avviato | PASS | nessun report preesistente |
| Gate G2B-31 nel percorso | PASS | usato in run (vedi §4) |

---

## 2. Target effettivamente verificato

| Campo | Valore | Match |
|-------|--------|-------|
| project | omnia-api (`1b31e62e…`) | sì |
| environment | production (`4d1606dc…`, match true) | sì |
| service | MongoDB (`687fe570…`) | sì |
| db locked | omnia | sì |
| mkOx present | true | — |
| mkOx selected | **false** | sì |
| integrity.ok | true | sì |

---

## 3. Cronologia tentativo unico

| Voce | Valore |
|------|--------|
| Avvii launcher | **1** |
| Tunnel avviati | **1** (`attempts=1`, `retry=false`) |
| Avvii mongosh | **0** |
| Retry | **nessuno** |
| `G2B33_START` UTC | `2026-12-05T10:25:12Z` |
| Gate UTC | `2026-12-05T10:25:20Z` |
| `G2B33_END` UTC | `2026-12-05T10:25:20Z` |
| Exit code | `1` |

Ordine: variables (`before_tunnel=true`) → connect → gate G2B-31 → **stop** (no mongosh).

---

## 4. Gate G2B-31

| Campo | Valore |
|-------|--------|
| ok | false |
| reason | `TUNNEL_LISTENER_PID_MISMATCH` |
| proc_alive | true |
| listening | true |
| pid_match | **false** |
| tcp_probe_used | **false** |
| owned / gate pid | 81 |
| port | 27118 |

Interpretazione (osservativa, non remediation): il listener su 27118 risulta presente, ma `ss` associa un **PID diverso** dal processo Popen `railway connect` (81). Il gate fail-closed ha bloccato mongosh come progettato — senza probe TCP connect/close.

---

## 5. Acquisizione

| Voce | Esito |
|------|--------|
| mongosh / mongosh_invoked | false / false |
| Conteggi / indici / metadati | **non ottenuti** |
| Letture documenti | no |
| Scritture / dump / restore | no |

---

## 6. Cleanup

| Voce | Esito |
|------|--------|
| cleanup.cleaned | true |
| cleanup.reason | `terminated` |
| Porta 27118 post | **libera** |

Nessuna esposizione di URI/token/password nel report.

---

## 7. SHA componenti (preflight)

| File | SHA-256 |
|------|---------|
| REPORT-G2B-32 | `681f198b69c42c8c4ed2c533ffcc4a7cdecd8c7945e82fc3114f506551ca0ae8` |
| `_g2b22_acquire_once.py` | `daa7deacb0188e18b32e37945a6179633950e5872bddd96cb31c528dbda618cd` |
| `_g2b22_run_once.sh` | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |

---

## 8. Consumo autorizzazione

**G2B-33: CONSUMATA** (anche in FAIL).  
Nessuna modifica al pacchetto. Nessun secondo tentativo.

**Verdetto finale: FAIL**

STOP.
