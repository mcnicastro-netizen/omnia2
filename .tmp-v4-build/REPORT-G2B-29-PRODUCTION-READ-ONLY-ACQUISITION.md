# REPORT — G2B-29 Production Read-Only Acquisition

Data: 2026-12-05  
Autorizzazione Founder: **G2B-29** (**CONSUMATA**)  
Pacchetto: G2B-28 READY · launcher LF G2B-27 · gate lifecycle G2B-24  
G2B-26: non riutilizzata

## Verdetto

**FAIL**

Acquisizione **non** completata.  
Causa: dopo gate `TUNNEL_USABLE_PRE_MONGOSH` (PASS), mongosh ha ricevuto `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118`.  
Motivo runner: `ACQUIRE_PARSE_OR_NOT_OK`.

Nessun retry. Nessuna seconda acquisizione.

---

## 1. Autorizzazione e perimetro

| Voce | Valore |
|------|--------|
| Auth | G2B-29 — un solo tentativo RO Production |
| Target | omnia-api / production / MongoDB / db omnia |
| Escluso | MongoDB-mkOx |
| Scope dati | soli conteggi, indici, metadati |
| Divieti | no documenti, no write, no dump/restore, no deploy, no retry |

---

## 2. Precondizioni (pre-remoto)

| Controllo | Esito |
|-----------|--------|
| Report G2B-27 / G2B-28 consultati | PASS |
| `_g2b22_run_once.sh` LF · SHA `9cd2abba…` | PASS |
| `bash -n` | PASS (`BASH_N_RC=0`) |
| Pin operativi (G2B-21 launcher, diag, runner, tunnel_lib, AGG) | PASS (integrity.ok) |
| `EXPECT["launcher"]` → `_g2b21e_launcher_lf.sh` | PASS (non modificato) |
| Gate G2B-24 nel percorso | PASS |
| G2B-29 non già avviato | PASS |
| Porta 27118 libera (pre) | PASS |

---

## 3. SHA componenti eseguiti

| Componente | SHA-256 |
|------------|---------|
| `_g2b22_run_once.sh` | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |
| `_g2b22_acquire_once.py` | `929f53a3856cc4dd4c2fe2e8a6e040d13f2b5f30b041d0eea46ea8ff81d381f7` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| `_g2b21e_launcher_lf.sh` (pin EXPECT) | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` |
| diag | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` |
| runner | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` |
| tunnel_lib | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` |

---

## 4. Identità Railway effettiva

| Campo | Valore | Match |
|-------|--------|-------|
| project | omnia-api (`1b31e62e-7ba7-4082-b643-72d221ee7fbe`) | sì |
| environment | production (`4d1606dc-6676-4b09-b088-7fececcd475b`) | sì (`environment_id_match=true`) |
| service | MongoDB (`687fe570-6b09-40e5-957e-7fac91f5c93e`) | sì |
| database locked | omnia | sì |
| mkOx present | true | — |
| mkOx selected | **false** | sì |

---

## 5. Cronologia tentativo unico

| Voce | Valore |
|------|--------|
| Avvii launcher | **1** |
| Tentativi tunnel | **1** (`retry=false`) |
| Tentativi acquisizione | **1** |
| Retry | **nessuno** |
| `G2B29_START` UTC | `2026-12-05T10:07:26Z` |
| Gate pre-mongosh UTC | `2026-12-05T10:07:35Z` |
| Result timestamp UTC | `2026-12-05T10:07:37Z` |
| `G2B29_END` UTC | `2026-12-05T10:07:37Z` |
| Exit code | `1` |

Ordine comandi (conforme G2B-24):  
`variables` (`before_tunnel=true`) → `connect --tunnel-only` → `pre_mongosh_tunnel_gate` → `mongosh`.

---

## 6. Tunnel e gate G2B-24

| Voce | Esito |
|------|--------|
| listener_ready | true |
| tcp_ready (ready iniziale) | true |
| elapsed_s_to_ready | 2.462 |
| owned_pid | 84 |
| pre_mongosh.ok | **true** |
| pre_mongosh.reason | `TUNNEL_USABLE_PRE_MONGOSH` |
| pre_mongosh.proc_alive | true |
| pre_mongosh.tcp_ok | true |
| mongosh | invocato (gate PASS) |
| mongosh rc | 1 |
| mongosh stderr (scrubbed) | `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118` |

**Nota diagnostica (non remediation):** il gate ha visto TCP OK; pochi secondi dopo mongosh ha trovato porta rifiutata. Possibile TOCTOU / effetto del probe TCP del gate su tunnel one-shot. **Non** corretto in G2B-29 (vietato).

---

## 7. Operazioni e risultati dati

| Voce | Esito |
|------|--------|
| Operazioni RO aggregate (AGG) | **non completate** |
| Conteggi / indici / metadati | **non disponibili** (nessun payload ok) |
| query_documents | false |
| acquire_documents | false |
| find / write / dump | non eseguiti |

---

## 8. Cleanup

| Voce | Esito |
|------|--------|
| tunnel.cleanup.cleaned | **true** |
| tunnel.cleanup.reason | `terminated` |
| Porta 27118 post-run | **libera** (`PORT_27118_FREE`) |
| Credenziali in report/log | non esposte (URI redacted) |

---

## 9. Errori — senza recupero

1. `ACQUIRE_PARSE_OR_NOT_OK` / mongosh `ECONNREFUSED 127.0.0.1:27118` dopo gate PASS.  
2. Nessun percorso alternativo, nessun secondo avvio.

---

## 10. Consumo autorizzazione

**G2B-29: CONSUMATA** (anche in FAIL).

**Verdetto finale: FAIL**

STOP. Nessuna ulteriore Production.
