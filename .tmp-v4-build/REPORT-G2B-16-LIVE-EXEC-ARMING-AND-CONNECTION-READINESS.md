# REPORT — G2B-16 LIVE_EXEC Arming and Connection Readiness

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-16 — IMPLEMENTAZIONE LOCALE E TEST LIVE_EXEC / CONNECTION READINESS — NESSUNA CONNESSIONE REMOTA, NESSUNA ACQUISIZIONE PRODUCTION**  
Verdetto step: **PASS CON LIMITAZIONI**  
Connessione remota / acquisizione Production: **NON ESEGUITE**

---

## 1. Diagnosi del blocco (da G2B-15)

Runner di partenza: `/tmp/g2b_mongo_ro_run_v5_1_5.sh`  
SHA (match G2B-15): `577f776d13e30aa3e4c42b7559721cbb48c45e7e4ed4d2dc143cfa126ad1d312`  
Tipo: file regolare · mode `0700` · no symlink · **preservato**.

Blocco esatto in V5.1.5:

```bash
[[ "${G2B_LIVE_EXEC:-0}" == "1" ]] || die "LIVE_EXEC_DISABLED"
die "LIVE_EXEC_REFUSED_IN_TREE"
```

Anche con auth/network/connect/LIVE_EXEC=1, il path terminava sempre con `LIVE_EXEC_REFUSED_IN_TREE`.  
Mancavano: fase `readiness` separata da `acquire`, consenso Founder di connessione distinto, backend mock di readiness, arm `REMOTE_EXEC` / `REMOTE_BINARIES` per l’exec reale.

---

## 2. Soluzione implementata

Nuovo runner **V5.1.6** (non sovrascrive V5.1.5):

```text
production + PHASE=readiness
  → CONNECT_AUTH (formula Founder connessione, exact match)
  → LIVE_EXEC deve essere esattamente "1" (assente/false/altro → STOP)
  → NETWORK=1 + CONNECT=1
  → identity omnia-api / production / MongoDB / DB omnia
  → CONNECT_BACKEND=mock → readiness mock PASS (connected=no, acquired=no)
  → CONNECT_BACKEND=live → plan cmdline; connect reale solo se
        REMOTE_EXEC=1 ∧ REMOTE_BINARIES=1 (altrimenti STOP)

production + PHASE=acquire
  → ACQUIRE_AUTH (formula Founder acquisizione, distinta)
  → LIVE_EXEC + network/connect arms
  → ACQUIRE_BACKEND=mock → pipeline G2B-15 (no remote)
  → ACQUIRE_BACKEND=live → stesso gate remote (non eseguito in G2B-16)
```

`LIVE_EXEC=1` ≠ autorizzazione Founder.  
Consensi documentati (future, exact match):

- Connessione: `OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION`
- Acquisizione: `OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA ACQUISIZIONE PRODUCTION`

---

## 3. File creati

| File | Ruolo |
|------|--------|
| `g2b_mongo_ro_run_v5_1_6.sh` | Runner LIVE_EXEC / readiness |
| `g2b_mongo_ro_live_exec_lib_v5_1_6.py` | Mock readiness + plan cmdline + policy |
| `g2b_mongo_ro_validate_g2b16.py` | Suite isolata |
| `_install_g2b16_package.py` | Installer |
| questo report | Deliverable |

Non modificati: V5.1.5, helper V5.1.4, evidenze storiche.

---

## 4. SHA-256 e permessi

| Path | SHA-256 | Mode |
|------|---------|------|
| `/tmp/g2b_mongo_ro_run_v5_1_6.sh` | `cc5c4929009221de7ada0a34ee41326548f6f6fceab8d947b877700b835ceb0e` | 0700 |
| `/tmp/g2b_mongo_ro_live_exec_lib_v5_1_6.py` | `d3fb790760cf5c0b81186568eab24770038410bc8fdaa51fec8530a72c2bbd58` | 0600 |
| `/tmp/g2b_mongo_ro_validate_g2b16.py` | `5dcf0c1f8b5c5a4b93e73c719073ed2270c08007920f454dbbb9c46ee6cf8a3a` | 0700 |
| `/tmp/g2b_mongo_ro_run_v5_1_5.sh` | `577f776d…` (invariato) | 0700 |
| scrub / probe / agg V5.1.4 | hash G2B-15 invariati | 0600 |

OUT: `/tmp/g2b-mongo-v5-1-6`

---

## 5. Matrice dipendenze

| Dipendenza | Stato |
|------------|--------|
| scrub/probe/agg/static/identity V5.1.4/V4 | pin hash, non modificati |
| op lib V5.1.5 | riusata per mock acquire |
| live lib V5.1.6 | nuova |
| Railway CLI | **assente** su PATH in questo host (`which-report`: railway_on_path=false) |
| mongosh | presente su PATH ma **mai invocato** |

---

## 6. Matrice gate e target

| Gate | STOP se fallisce |
|------|------------------|
| LIVE_EXEC unset/empty | `LIVE_EXEC_REQUIRED` |
| LIVE_EXEC=false/0 | `LIVE_EXEC_DISABLED` |
| LIVE_EXEC≠1 | `LIVE_EXEC_INVALID` |
| LIVE_EXEC + DISABLE / network+offline | `LIVE_CONFLICT` |
| CONNECT_AUTH assente/mismatch | `CONNECT_AUTH_REQUIRED` / `MISMATCH` |
| ACQUIRE_AUTH assente (fase acquire) | `ACQUIRE_AUTH_REQUIRED` |
| NETWORK / CONNECT arms | `NETWORK_DISABLED` / `CONNECT_NOT_ARMED` |
| Target identity | `IDENTITY_REJECT` |
| DB/service override | `DB_OVERRIDE_FORBIDDEN` / `SERVICE_OVERRIDE_FORBIDDEN` |
| REMOTE_EXEC / REMOTE_BINARIES | `REMOTE_EXEC_DISABLED` / `REMOTE_BIN_DISABLED` |
| Phase | `PHASE_REQUIRED` / `PHASE_INVALID` |

Target vincolato: `omnia-api` · `production` · `MongoDB` · DB `omnia` · no mkOx.

---

## 7. Matrice test (sintesi)

Dettaglio: `/tmp/g2b-mongo-v5-1-6/g2b16_suite_results.tsv`  
Copertura: LIVE_EXEC assente/false/malformato/contraddittorio; readiness mock PASS; wrong project/env/service/db/mkOx; CLI missing sim; auth fail sim; connect auth; acquire senza consenso; remote gates; RO/write/find/admin; helper alterato; symlink; incomplete/timeout/secrets; marker absent/stderr-only; nonzero; argv; phase; V5.1.5 ancora refused; no unguarded exec.

---

## 8. Risultato suite

| Metrica | Valore |
|---------|--------|
| PASS | **53** |
| FAIL | **0** |
| Exit | **0** |

---

## 9. Integrazione V5.1.4

Hash scrub/probe/agg invariati · pin nel runner · marker scrubbed nel mock readiness · nessun helper modificato.

---

## 10. Integrità storica V5.1.5

SHA V5.1.5 invariato · `LIVE_EXEC_REFUSED_IN_TREE` ancora riproducibile sul binario storico · V5.1.6 è il successore.

---

## 11. Prova assenza connessioni remote

| Prova | Esito |
|-------|--------|
| Nessuna linea exec unguarded `railway`/`mongosh` nel runner | PASS |
| Suite senza subprocess railway/mongosh | PASS |
| Meta readiness: `connected=no` `railway_invoked=no` `mongosh_invoked=no` `network=no` | PASS |
| `which-report` → `invoked: false` | PASS |
| REMOTE_BINARIES default off → `REMOTE_BIN_DISABLED` | PASS |
| Nessuna acquisizione Production | PASS |

---

## 12. Dipendenze ancora aperte

1. **Railway CLI non installata/non sul PATH** in questo host — readiness `CONNECT_BACKEND=live` senza `SKIP_CLI_CHECK` fermerebbe con `RAIL_CLI_MISSING`.  
2. Exec remoto reale richiede futura auth Founder + `G2B_REMOTE_EXEC=1` + `G2B_REMOTE_BINARIES=1` (oggi `REMOTE_BIN_REFUSED` anche oltre).  
3. Status Production reale non usato (solo fixture).

Parte locale LIVE_EXEC/readiness: **completa e verificata**.

---

## 13. Comando previsto per step successivo (NON eseguito)

Readiness mock (locale, già validato in suite — non rieseguire come operazione remota):

```bash
G2B_MODE=operational \
G2B_OPERATIONAL_BACKEND=production \
G2B_PRODUCTION_PHASE=readiness \
G2B_CONNECT_BACKEND=mock \
G2B_PRODUCTION_CONNECT_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION' \
G2B_LIVE_EXEC=1 \
G2B_ALLOW_NETWORK=1 \
G2B_PRODUCTION_CONNECT=1 \
G2B_STATUS_FIXTURE=/path/to/status.json \
bash /tmp/g2b_mongo_ro_run_v5_1_6.sh
```

Futura connessione reale (richiede nuova auth Founder; **non eseguita**):

```bash
G2B_MODE=operational \
G2B_OPERATIONAL_BACKEND=production \
G2B_PRODUCTION_PHASE=readiness \
G2B_CONNECT_BACKEND=live \
G2B_PRODUCTION_CONNECT_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2-B-MONGO-RO-AGG — UNA SOLA CONNESSIONE PRODUCTION' \
G2B_LIVE_EXEC=1 \
G2B_ALLOW_NETWORK=1 \
G2B_PRODUCTION_CONNECT=1 \
G2B_ATTEMPT_CONNECT=1 \
G2B_REMOTE_EXEC=1 \
G2B_REMOTE_BINARIES=1 \
G2B_STATUS_FIXTURE=/path/to/railway_status_production.json \
bash /tmp/g2b_mongo_ro_run_v5_1_6.sh
```

Nota: con il binario attuale, anche con tutti i flag, l’ultima istruzione resta `STOP:REMOTE_BIN_REFUSED` finché uno step autorizzato non sostituisce quel refuse con l’exec `railway connect MongoDB` documentato nel plan.

---

## 14. Condizioni per futura autorizzazione

1. Review report + hash V5.1.6.  
2. Disponibilità Railway CLI autenticata (senza usarla in G2B-16).  
3. Auth Founder distinta per **una sola connessione** (formula §2).  
4. Eventuale step che arma l’exec al posto di `REMOTE_BIN_REFUSED`.  
5. Solo dopo connessione validata: auth distinta di **acquisizione** aggregata.  
6. G2B-16 **non** autorizza G2B-17 né connect/acquire.

---

## 15. Criteri di accettazione

| Criterio | Esito |
|----------|--------|
| Percorso LIVE_EXEC implementato localmente | **PASS** |
| Fail-closed / target vincolato | **PASS** |
| Suite PASS | **PASS** (53/0/exit 0) |
| Predisposto al collegamento successivo | **PASS** (plan + gates) |
| Dipendenza esterna CLI Railway | **limitazione** |

### Verdetto complessivo

**PASS CON LIMITAZIONI** — limitazione: Railway CLI assente su PATH; exec remoto ancora deliberatamente rifiutato (`REMOTE_BIN_REFUSED`) in attesa di auth Founder dedicata.

---

## 16. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §16 (LF): `027230943b0266a40df1c59bf6427792713bcf6262705fd396864da48b86adb6`

---

## 17. STOP FINALE

Nessun Railway connect/run/link · nessun MongoDB · nessun mongosh · nessuna acquisizione · nessun retry remoto · nessun G2B-17.

STOP — attendere nuova decisione Founder.
