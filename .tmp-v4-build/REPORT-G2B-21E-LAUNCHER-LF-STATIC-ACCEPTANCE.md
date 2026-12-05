# REPORT — G2B-21E Launcher LF Static Acceptance

Data: 2026-12-04  
Mandato: creazione e verifica statica nuovo launcher LF  
Autorizzazione implementazione:

> OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE — G2B-21E — CREAZIONE E VERIFICA STATICA NUOVO LAUNCHER LF — NESSUNA ESECUZIONE REMOTA, NESSUN TUNNEL, NESSUNA ACQUISIZIONE MONGODB

Verdetto tecnico launcher: **APPROVABILE**  
Autorizzazione Founder G2B-21 (tunnel Production): **RICEVUTA · NON CONSUMATA**  
Esecuzione launcher / Railway / tunnel / MongoDB: **NON ESEGUITI**

---

## 1. Perimetro rispettato

| Attività | Eseguita |
|----------|----------|
| Nuovo wrapper LF `_g2b21e_launcher_lf.sh` | sì |
| Modifica `_g2b21_remote_tunnel_diag.py` | **no** (SHA invariato) |
| Controlli statici file-only | sì · 33/33 PASS |
| Test locali non remoti (ispezione) | sì |
| Esecuzione launcher (path armato) | **no** |
| Accesso Railway / tunnel / acquisizione | **no** |

---

## 2. Hash

| Artefatto | SHA-256 |
|-----------|---------|
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` |
| `_g2b21e_static_accept.py` | `b9c759f5a5fc86b53b5f8b962c6137a8173d90abbc1b1f1eb1370fc8f54cc36d` |
| `g2b_mongo_ro_validate_g2b21e.py` (alias → static_accept) | `dfb1e599bc443cad50b2418302fe7b72b606953c46f4fdadc0241d874c716b60` |
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` (= G2B-21C) |
| `g2b21e_suite_results.tsv` | `3379a7c715b533f2b077a850ba9caa2d51dc51a3d01031076f1579cd6543c679` |
| `g2b21e_static_result.json` | `e2c304feb8782e2b3cf47fd45a77720c840499eb1f00211f20f2833f1f8bb086` |
| Runner V5.1.8 | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` (invariato) |
| Tunnel lib V5.1.8 | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` (invariato) |

LF: launcher `cr_count=0`. Contrasto con `_g2b21_run_live_once.sh` (CRLF, **non usato**).

---

## 3. Proprietà verificate del launcher

| Controllo | Esito |
|-----------|--------|
| Pin SHA diag `447e50ac…` prima di qualsiasi path live | PASS |
| `G2B21_ALLOW_LIVE_TUNNEL="1"` | PASS |
| `G2B21_LIVE_AUTH` = formula G2B-21 esatta (match diag) | PASS |
| Non usa `G2B_LIVE_EXEC` del runner | PASS |
| Unset offline/mock | PASS |
| Una sola invocazione `python3 "${SCRIPT}"` | PASS |
| Nessun `while`/`until` (no retry) | PASS |
| `ATTEMPTS_MAX=1` · `RETRY=0` | PASS |
| Target lock banner `omnia-api/production/MongoDB/27118` | PASS |
| Nessun `railway` diretto nel launcher (solo via diag) | PASS |
| Nessun mongosh / query / keys add | PASS |
| Guard `G2B21E_STATIC_ACCEPTANCE=1` → exit 90 **prima** di arm/exec | PASS (ordine statico) |
| Non riscrive il diag | PASS |

Target Production effettivo resta pinato nello script approvato (`omnia-api` / `production` / `MongoDB` / `27118` / IDs G2B-18).

---

## 4. Suite statica

Metodo: `_g2b21e_static_accept.py` — **pure static file inspection** (nessuna esecuzione del launcher armato, nessun Railway).

Risultato: **33/33 PASS** · `launcher_executed=false` · `g2b21_auth_consumed=false`

Evidenza: `g2b21e_suite_results.tsv`, `g2b21e_static_result.json`

---

## 5. Matrice test / evidenza / verdetto

| ID | Controllo | Evidenza | Verdetto |
|----|-----------|----------|----------|
| C1 | Launcher LF creato | SHA `69b0823a…`, cr=0 | **PASS** |
| C2 | Diag invariato | SHA `447e50ac…` | **PASS** |
| C3 | Doppio arm + formula auth | T07–T08, T26 | **PASS** |
| C4 | Target Production / no retry | T15–T16, T27–T28, T13–T14 | **PASS** |
| C5 | Percorso unico a diag | T12, T21, T24 | **PASS** |
| C6 | V5.1.8 invariato | T29–T30 | **PASS** |
| C7 | Nessuna esecuzione remota in G2B-21E | meta JSON | **PASS** |
| C8 | Auth G2B-21 non consumata | meta JSON | **PASS** |

---

## 6. Relazione con wrapper CRLF precedente

`_g2b21_run_live_once.sh` resta fuori SoT (CRLF, non in G2B-21C). Il veicolo candidato per un futuro consumo di G2B-21 è **solo** `_g2b21e_launcher_lf.sh` @ `69b0823a…`.

---

## 7. Decisione

| Domanda | Risposta |
|---------|----------|
| Launcher tecnicamente **APPROVABILE**? | **Sì** |
| Si può consumare G2B-21 ora? | **Solo dopo decisione Founder** su questo report |
| G2B-21 già consumata? | **No** |

Prossimo passo (non eseguito): se Founder conferma, un solo run di `_g2b21e_launcher_lf.sh` **senza** `G2B21E_STATIC_ACCEPTANCE`, consumando l’auth G2B-21 già concessa.

---

## 8. STOP

Nessun tunnel. Nessuna query. Nessuna acquisizione. Nessun accesso Railway in questo STEP.

---

## 9. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §9 (LF): `57ac5439a3250ae824266c6d342e415d8ce4f197184ea62f8dbf6140bfa358d9`
