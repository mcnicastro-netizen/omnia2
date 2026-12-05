# REPORT — G2B-17 Railway CLI / Remote Exec Readiness (locale)

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-17 — RISOLUZIONE LOCALE RAILWAY CLI / REMOTE EXEC READINESS — NESSUNA CONNESSIONE REMOTA, NESSUNA ACQUISIZIONE PRODUCTION**  
Verdetto step: **PASS**  
Connessione remota / acquisizione Production: **NON ESEGUITE** · binario `railway` **mai invocato**

---

## 1. Diagnosi

### 1.1 Railway CLI «assente su PATH»

Non era assente dal sistema: era **fuori PATH**.

| Campo | Valore |
|-------|--------|
| Package | `@railway/cli` **5.77.1** |
| Entry ELF | `/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway` |
| Magic | `ELF` 64-bit |
| SHA-256 ELF | `78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b` |
| Wrapper JS | `…/bin/railway.js` (symlink fnm `bin/railway` → JS) |
| Su PATH | **false** |
| Eseguito in G2B-17 | **no** |

V5.1.6 usava solo `command -v railway` → falso negativo `RAIL_CLI_MISSING`.

### 1.2 `STOP:REMOTE_BIN_REFUSED` (V5.1.6)

Dopo `REMOTE_EXEC=1` ∧ `REMOTE_BINARIES=1`, il runner V5.1.6 eseguiva sempre:

```bash
die "REMOTE_BIN_REFUSED"
```

Era un **blocco implementativo intenzionale** (G2B-16), non un fallimento CLI. Impediva di dichiarare readiness remote-exec anche con CLI e plan pronti.

---

## 2. Soluzione V5.1.7

1. **Resolver** `g2b_mongo_ro_rail_cli_resolve_v5_1_7.py`: cerca `G2B_RAILWAY_BIN` → PATH → path fnm noto; preferisce ELF pinnato; **non esegue** railway.  
2. **Runner** `g2b_mongo_ro_run_v5_1_7.sh`: live readiness risolve CLI off-PATH; `remote_connect_exec` diventa readiness (plan + meta `remote_exec_ready=yes`, `connected=no`).  
3. **Blocco residuo consapevole**: `G2B_REMOTE_CONNECT_EXEC=1` → `STOP:REMOTE_CONNECT_BLOCKED` (nessun exec; serve auth Founder futura di connessione reale).  
4. V5.1.6 preservato: ancora `REMOTE_BIN_REFUSED` se armato.

---

## 3. File creati

| File | Ruolo |
|------|--------|
| `g2b_mongo_ro_run_v5_1_7.sh` | Runner V5.1.7 |
| `g2b_mongo_ro_rail_cli_resolve_v5_1_7.py` | Discovery/pin CLI |
| `g2b_mongo_ro_live_exec_lib_v5_1_7.py` | Plan cmdline con path assoluto |
| `g2b_mongo_ro_validate_g2b17.py` | Suite |
| `_install_g2b17_package.py` | Installer |
| questo report | Deliverable |

---

## 4. SHA-256

| Path | SHA-256 |
|------|---------|
| `/tmp/g2b_mongo_ro_run_v5_1_7.sh` | `3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805` |
| `/tmp/g2b_mongo_ro_rail_cli_resolve_v5_1_7.py` | `6470c8f98acc662214a007345810e0d193ef2c492a6ba52ab1f5d0384a0637b7` |
| `/tmp/g2b_mongo_ro_live_exec_lib_v5_1_7.py` | `ff7a0270d8f55d27823cb84e0ff4b67ddecbf2970ef8bf7c7896073b28d29001` |
| `/tmp/g2b_mongo_ro_validate_g2b17.py` | `e3894eb0092648f239e86346fc6ee232d415d6ffa784397af7645fd92210476d` |
| `/tmp/g2b_mongo_ro_run_v5_1_6.sh` | `cc5c4929009221de7ada0a34ee41326548f6f6fceab8d947b877700b835ceb0e` (invariato) |
| Railway ELF (pin) | `78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b` |

OUT: `/tmp/g2b-mongo-v5-1-7`

---

## 5. Matrice dipendenze

| Dipendenza | Stato |
|------------|--------|
| Helper V5.1.4 | invariati |
| Runner V5.1.6 | preservato |
| Railway CLI 5.77.1 ELF | risolto off-PATH, pin OK, non eseguito |
| mongosh | su PATH (`/usr/bin/mongosh`), non invocato in G2B-17 remote connect |

---

## 6. Matrice gate (delta vs G2B-16)

| Situazione | V5.1.6 | V5.1.7 |
|------------|--------|--------|
| CLI solo off-PATH | `RAIL_CLI_MISSING` | resolve + pin → OK |
| REMOTE_EXEC+BINARIES, attempt connect | `REMOTE_BIN_REFUSED` | `remote_exec_ready=yes` + LOCAL_PASS |
| `REMOTE_CONNECT_EXEC=1` | n/a | `REMOTE_CONNECT_BLOCKED` (no exec) |

---

## 7–8. Suite

`python3 /tmp/g2b_mongo_ro_validate_g2b17.py`  
**34 PASS / 0 FAIL / exit 0**  
TSV: `/tmp/g2b-mongo-v5-1-7/g2b17_suite_results.tsv`

Evidenze chiave: resolve pin ELF; live ready; remote_exec_ready senza invoke; connect ancora blocked; V5.1.6 ancora refused; mkox reject; no unguarded exec.

---

## 9. Integrazione V5.1.4 / 10. Integrità V5.1.6

Scrub/agg hash invariati · V5.1.6 SHA invariato · `REMOTE_BIN_REFUSED` riproducibile sul binario storico.

---

## 11. Prova assenza remoto

| Prova | Esito |
|-------|--------|
| Resolver `executed: false` | PASS |
| Meta `railway_invoked=no` `network=no` `connected=no` | PASS |
| Nessuna exec `$RAILWAY_BIN` / `railway` / `mongosh` nel runner | PASS |
| Suite senza subprocess railway/mongosh | PASS |
| `REMOTE_CONNECT_EXEC=1` → STOP senza rete | PASS |

---

## 12. Residui aperti

1. **Connessione Production reale** ancora non autorizzata / non implementata come exec (`REMOTE_CONNECT_BLOCKED`).  
2. CLI non sul PATH di sistema (ok via resolve; eventuale symlink PATH è scelta Founder, non fatta qui).  
3. Auth Founder distinta ancora necessaria per un solo `railway connect`.

---

## 13. Comando futuro (NON eseguito)

Readiness remote-exec locale (già dimostrata in suite):

```bash
G2B_MODE=operational \
G2B_OPERATIONAL_BACKEND=production \
G2B_PRODUCTION_PHASE=readiness \
G2B_CONNECT_BACKEND=live \
G2B_PRODUCTION_CONNECT_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION' \
G2B_LIVE_EXEC=1 G2B_ALLOW_NETWORK=1 G2B_PRODUCTION_CONNECT=1 \
G2B_ATTEMPT_CONNECT=1 G2B_REMOTE_EXEC=1 G2B_REMOTE_BINARIES=1 \
G2B_STATUS_FIXTURE=/path/to/status.json \
bash /tmp/g2b_mongo_ro_run_v5_1_7.sh
```

Futuro connect reale richiederà nuova auth Founder che autorizzi l’exec al posto di `REMOTE_CONNECT_BLOCKED` (non G2B-17).

---

## 14. Condizioni per successiva autorizzazione

1. Review report + pin ELF.  
2. Decisione se accettare path fnm come SoT CLI.  
3. Auth distinta **una sola connessione** Production.  
4. Solo dopo: eventuale acquisizione aggregata (auth ulteriore).  
5. G2B-17 **non** autorizza G2B-18 né connect/acquire.

---

## 15. Criteri

| Criterio | Esito |
|----------|--------|
| CLI individuata e verificata | **PASS** |
| `REMOTE_BIN_REFUSED` risolto a livello readiness | **PASS** |
| Exec reale ancora bloccato senza nuova auth | **PASS** |
| Suite PASS | **PASS** (34/0/0) |
| Nessuna connessione/acquisizione | **PASS** |

### Verdetto

**PASS**

---

## 16. SHA-256 report

SHA-256 del contenuto report **esclusa** la riga hash di §16 (LF): `4fae22a11371bcd97657d8bca2fab64a9265c475cb4caccb981d2b3b0f86560b`

---

## 17. STOP

Nessun Railway remoto · nessun MongoDB · nessun mongosh connect · nessuna acquisizione · nessun G2B-18.

STOP — attendere decisione Founder.
