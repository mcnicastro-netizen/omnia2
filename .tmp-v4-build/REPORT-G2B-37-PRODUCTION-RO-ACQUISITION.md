# REPORT — G2B-37 Production Read-Only Acquisition

Data: 2026-12-05  
Autorizzazione Founder: **G2B-37** (**CONSUMATA**)  
Pacchetto: G2B-36 READY · acquire G2B-35 · gate owner descendant · launcher LF G2B-27  
Ambito: **un solo** tunnel · **un solo** mongosh · zero retry · zero modifica/deploy

## Verdetto

**FAIL**

Classificazione errore: **mongosh connect ECONNREFUSED** dopo gate G2B-35 PASS  
(`ACQUIRE_PARSE_OR_NOT_OK` / `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118`).  
Aggregazioni **non** eseguite. Conteggi/indici/metadati **non** ottenuti. Nessun retry.

---

## 1. Preflight (obbligatorio)

| Controllo | Esito | Evidenza |
|-----------|-------|----------|
| Report G2B-36 SHA-256 | PASS | `10fc902754a548304b5bdc129d2b776ff561116e48eb3186396aaa0088d3c4e3` |
| acquire G2B-35 SHA-256 | PASS | `00d1479f8b4414fae1a48b196e2253a2cb9a5b79af916de98ecd7ef984120de8` |
| launcher `_g2b22_run_once.sh` | PASS | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |
| AGG `_g2b22_agg_ro.js` | PASS | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| EXPECT launcher (integrity) | PASS | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` |
| Pacchetto = G2B-36 approvato | PASS | SHA componenti invariati vs G2B-36 |
| Porta 27118 pre | PASS | libera |
| Target Railway (project/env/service) | PASS | omnia-api / production / MongoDB; mkOx escluso |
| Auth G2B-37 presente · no modifiche post-G2B-36 | PASS | preflight OK · nessun report G2B-37 preesistente |
| Gate path G2B-35 | PASS | usato in run (vedi §4) |

Nessun blocco preflight → esecuzione autorizzata avviata.

---

## 2. Target effettivamente verificato

| Campo | Valore | Match |
|-------|--------|-------|
| project | omnia-api (`1b31e62e-7ba7-4082-b643-72d221ee7fbe`) | sì |
| environment | production (`4d1606dc-6676-4b09-b088-7fececcd475b`, match true) | sì |
| service | MongoDB (`687fe570-6b09-40e5-957e-7fac91f5c93e`) | sì |
| db locked | omnia | sì |
| mkOx present | true | — |
| mkOx selected | **false** | sì |
| integrity.ok | true | sì (launcher/diag/runner/tunnel_lib/agg/scrub/cli/v518) |

---

## 3. Cronologia tentativo unico

| Voce | Valore |
|------|--------|
| Avvii launcher | **1** |
| Tunnel avviati | **1** (`attempts=1`, `retry=false`) |
| Avvii mongosh | **1** |
| Retry | **nessuno** |
| `G2B37_START` UTC | `2026-12-05T10:37:34Z` |
| Gate UTC | `2026-12-05T10:37:43Z` |
| `G2B37_END` UTC | `2026-12-05T10:37:44Z` |
| Exit code | `1` |
| Artifacts | `g2b22_result.json` SHA `13f4bea0b07e695ffc09c0174dcbf94d875ea330a5f2837b5560f44bad93cec7` |

Ordine: integrity → identity → variables (`before_tunnel=true`) → connect `--tunnel-only -P 27118` → gate G2B-35 PASS → mongosh (1×) → **ECONNREFUSED** → cleanup.

---

## 4. Gate G2B-35 (pre-mongosh)

| Campo | Valore |
|-------|--------|
| ok | **true** |
| reason | `TUNNEL_LISTENER_OWNER_DESCENDANT` |
| proc_alive | true |
| listening | true |
| tunnel PID (owned / Popen) | **81** |
| listener owner PID (`ss`) | **94** |
| owner_relation | **descendant** |
| tunnel_starttime | 1486 |
| owner_starttime | 1612 |
| tcp_probe_used | **false** |
| inspection_error | null |
| pgid | 81 |
| port | 27118 |

Esito appartenenza: **PASS** — owner PID 94 verificato come discendente effettivo del tunnel PID 81 via `/proc` (ppid + starttime). Nessuna probe TCP connect/close. Mongosh è stato il primo client TCP previsto.

---

## 5. Acquisizione

| Voce | Esito |
|------|--------|
| mongosh invocato | **sì** (1×) |
| mongosh rc | **1** |
| stderr (scrubbed) | `MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27118` |
| reason overall | `ACQUIRE_PARSE_OR_NOT_OK` |
| Conteggi / indici / metadati | **non ottenuti** |
| Letture documenti applicativi | no (`query_documents=false`, `acquire_documents=false`) |
| Scritture / dump / restore | no |
| Database target | omnia (locked; nessuna query eseguita) |

---

## 6. Cleanup

| Voce | Esito |
|------|--------|
| cleanup.cleaned | true |
| cleanup.reason | `terminated` |
| cleanup.pid / pgid | 81 / 81 |
| Porta 27118 post | **libera** (`PORT_27118_FREE`) |

Nessuna esposizione di URI/token/password nel report o nello stdout operativo.

---

## 7. SHA componenti (preflight + post)

| File | SHA-256 |
|------|---------|
| REPORT-G2B-36 | `10fc902754a548304b5bdc129d2b776ff561116e48eb3186396aaa0088d3c4e3` |
| `_g2b22_acquire_once.py` (G2B-35) | `00d1479f8b4414fae1a48b196e2253a2cb9a5b79af916de98ecd7ef984120de8` |
| `_g2b22_run_once.sh` | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| `g2b22_result.json` (questo run) | `13f4bea0b07e695ffc09c0174dcbf94d875ea330a5f2837b5560f44bad93cec7` |

---

## 8. Error classification

| Voce | Valore |
|------|--------|
| Classe | `MONGOSH_ECONNREFUSED_AFTER_GATE_PASS` |
| Fase fallita | acquisizione (post-gate) |
| Gate | PASS (discendente) |
| Tunnel listener ready | true (`listen_observed_nondestructive`) |
| Sintomo | mongosh non riesce a connettersi a `127.0.0.1:27118` nonostante LISTEN + owner OK al gate |
| Retry | **vietato / non eseguito** |
| Remediazione Production | **non eseguita** (STOP dopo tentativo unico) |

Nota osservativa (non remediation): lo stesso sintomo ECONNREFUSED era già emerso in G2B-22/G2B-29; G2B-35 ha rimosso il falso negativo di ownership, ma la connettività E2E tunnel→mongosh resta non dimostrata in Production.

---

## 9. Consumo autorizzazione

**G2B-37: CONSUMATA** (anche in FAIL).  
Nessuna modifica a codice/config/variabili/deploy. Nessun secondo tentativo.  
Prossimo passo ammesso solo: diagnosi **locale** con nuova autorizzazione Founder se si ripropone Production.

**Verdetto finale: FAIL**

---

## 10. SHA-256 di questo report

Il digest del file è nel sidecar `REPORT-G2B-37-PRODUCTION-RO-ACQUISITION.md.sha256` (evita self-reference incoerente nel corpo).

Verifica: `sha256sum -c REPORT-G2B-37-PRODUCTION-RO-ACQUISITION.md.sha256`

STOP. Autorizzazione G2B-37 consumata. Nessun secondo tentativo Production.
