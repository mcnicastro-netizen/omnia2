# REPORT — G2B-22A Bootstrap Static Review

Data: 2026-12-05  
Mandato: verifica statica pre-esecuzione — **nessun bootstrap, nessun Railway/MongoDB live, auth G2B-22 NON consumata**

Verdetto tecnico percorso G2B-22: **APPROVABILE** (dopo remediation statica in-scope)  
Autorizzazione Founder G2B-22: **RICEVUTA · NON CONSUMATA**

---

## 1. Metodo

| Attività | Eseguita |
|----------|----------|
| Lettura integrale `_g2b22_bootstrap_run.py` | sì |
| Lettura / CFG di `_g2b22_acquire_once.py`, `_g2b22_run_once.sh`, agg | sì |
| Confronto vs auth G2B-22 e artefatti G2B-21 | sì |
| Esecuzione bootstrap / tunnel / mongosh Production | **no** |
| Remediation statica (gate execute, agg listIndexes-only, sessione unica) | sì · senza remote |

---

## 2. Catena di invocazione (CFG)

```
_g2b22_bootstrap_run.py
  ├─ IF G2B22A_STATIC_ACCEPTANCE=1 → exit 90 (STOP, no acquire)
  ├─ IF G2B22_EXECUTE≠1 → exit 91 (STOP, no acquire)
  └─ ELSE arma env + subprocess → _g2b22_acquire_once.py
        ├─ require_auth (EXECUTE + ALLOW + formula G2B-22)
        ├─ integrity hash (launcher/diag/runner/tunnel/agg/scrub/cli)
        ├─ static_ro_gates (check-agg + static_check locali)
        ├─ railway whoami / list / service list  [REMOTE API]
        ├─ Popen: railway connect MongoDB --tunnel-only -P 27118  [1×]
        ├─ railway variables --service MongoDB --json  [REMOTE; secret in RAM, non loggato]
        └─ mongosh [REDACTED_URI] --eval identityGate+load(_g2b22_agg_ro.js)  [1 sessione]
              └─ cleanup killpg + verify porta libera
```

`_g2b22_run_once.sh` è veicolo alternativo equivalente (stessi gate 90/91).

---

## 3. Hash artefatti (osservati ora)

| Artefatto | SHA-256 | Note |
|-----------|---------|------|
| `_g2b22_bootstrap_run.py` | `b52969bbce930f041702cba7c640f26793cfafc610930a7dc897e954654984da` | post-remediation |
| `_g2b22_acquire_once.py` | `e847135d0771fdebea4afd0154b136f0e1d5fca8bd87776ddef77939196bba51` | post-remediation |
| `_g2b22_run_once.sh` | `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24` | post-remediation |
| `_g2b22_agg_ro.js` | `7c8fb27d39aada9d661077d8bc351cd9b5db37cdf2f300d234b272fc54c6d9b9` | nuovo; no getIndexes |
| `g2b_mongo_ro_agg_v5_1_4.js` | `02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f` | **invariato** (non usato dal path G2B-22) |
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` | invariato |
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | invariato |
| `g2b_mongo_ro_run_v5_1_8.sh` | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | invariato · non esegue remote |

---

## 4. Difetti trovati (pre-remediation) e chiusura

| ID | Difetto | Gravità | Remediation | Chiuso? |
|----|---------|---------|-------------|---------|
| D1 | Bootstrap armava ALLOW/AUTH e lanciava acquire **senza** gate di execute post-review | Alta | `G2B22A_STATIC_ACCEPTANCE`→90; `G2B22_EXECUTE≠1`→91 | **SÌ** |
| D2 | Agg V5.1.4 aveva fallback `getIndexes()` (non “esclusivamente listIndexes”) | Alta vs letterale auth | Nuovo `_g2b22_agg_ro.js` senza getIndexes; V5.1.4 non toccato | **SÌ** |
| D3 | Due processi mongosh (probe + load) | Media vs “una sola sessione” | Un solo `--eval` identity+load | **SÌ** |
| D4 | V5.1.8 non può acquisire live (`REMOTE_CONNECT_BLOCKED`) | Info | Orchestratore G2B-22 dedicato; V5.1.8 non modificato | **SÌ** (by design) |

---

## 5. Matrice comandi raggiungibili

| # | Comando | Remoto? | Quando | Esito review |
|---|---------|---------|--------|--------------|
| 1 | hash/integrity file locali | no | sempre (pre) | PASS |
| 2 | `live_exec check-agg` / `static_check` su `_g2b22_agg_ro.js` | no | pre | PASS (policy) |
| 3 | `railway whoami` | sì API | post-gate | PASS (identità) |
| 4 | `railway list --json` | sì API | post-gate | PASS (target pin) |
| 5 | `railway service list …` | sì API | post-gate | PASS (MongoDB id) |
| 6 | `railway connect MongoDB --tunnel-only -P 27118` | sì SSH | 1× | PASS (path G2B-21) |
| 7 | `railway variables --service MongoDB --json` | sì API | 1× | PASS con redaction (URI non loggato) |
| 8 | `mongosh … identity+load(_g2b22_agg_ro.js)` | sì via tunnel | 1 sessione | PASS (RO allowlist) |
| 9 | find / countDocuments / dump / write / deploy | — | **non raggiungibili** | PASS |

### Operazioni Mongo nel agg G2B-22A

| Op | Forma | Consenti auth? |
|----|-------|----------------|
| hello / buildInfo | runCommand | sì (metadati) |
| dbStats | runCommand | sì (metadati) |
| getCollectionNames | names only | sì (inventario) |
| collStats | `runCommand({collStats:name})` | sì* |
| listIndexes | `runCommand({listIndexes:name})` | sì |
| getIndexes | **assente** | n/a |
| find / docs | **assente** | n/a |

\*Residuo: auth cita `$collStats` (aggregation stage); il package SoT usa il **comando** `collStats` (stessi metadati storage/count). Accettato come allineamento al pacchetto pinato, non come lettura documenti.

---

## 6. Target

Pin hardcoded in acquire (match G2B-21):

- project `omnia-api` / `1b31e62e-…`
- env `production` / `4d1606dc-…`
- service `MongoDB` / `687fe570-…`
- db `omnia`
- port `27118`
- `mkox_selected: false`

---

## 7. Tunnel / cleanup / redazione / errori

| Controllo | Esito |
|-----------|--------|
| Un solo tentativo tunnel | sì (`attempts:1`, no retry loop) |
| `start_new_session` + `killpg` | sì |
| `finally` cleanup se vivo | sì |
| Porta left-open → non PASS pieno | sì |
| URI/secret in report | scrub DENY + `[REDACTED_URI]` |
| Fail-closed su integrity/identity/tunnel/creds | sì · return dedicati |

---

## 8. Confronto auth Founder G2B-22

| Requisito | Conformità |
|-----------|------------|
| Solo aggregazioni RO conteggi/indici/metadati | **SÌ** (path post-fix) |
| DB omnia / Production MongoDB | **SÌ** |
| Nessuna lettura documenti | **SÌ** |
| Nessuna scrittura/dump/deploy | **SÌ** |
| Tunnel G2B-21 senza modificare artefatti G2B-21 | **SÌ** |
| Un tentativo / no retry | **SÌ** |
| Non modificare V5.1.8 | **SÌ** |

---

## 9. Matrice controlli

| ID | Controllo | Verdetto |
|----|-----------|----------|
| C1 | Bootstrap non eseguito in 22A | **PASS** |
| C2 | Gate static/execute sul bootstrap | **PASS** |
| C3 | G2B-21 / V5.1.8 / V5.1.4 invariati | **PASS** |
| C4 | Target pin corretto | **PASS** |
| C5 | Solo ops RO allowlist (post-fix) | **PASS** |
| C6 | No find/dump/write path | **PASS** |
| C7 | Cleanup process group previsto | **PASS** |
| C8 | Auth G2B-22 non consumata | **PASS** |

---

## 10. Verdetto

**APPROVABILE** per una successiva decisione Founder di esecuzione.

Residuo accettato (non bloccante): nomenclatura `collStats` command vs `$collStats` stage.

---

## 11. Comando esatto da sottoporre a decisione successiva

Solo dopo GO Founder esplicito post-G2B-22A:

```bash
G2B22_EXECUTE=1 wsl.exe -e python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b22_bootstrap_run.py
```

Precondizioni del comando:

- SHA bootstrap `b52969bb…`
- SHA acquire `e847135d…`
- SHA agg `7c8fb27d…`
- **Non** impostare `G2B22A_STATIC_ACCEPTANCE`
- Consuma auth G2B-22 in quel momento

Alternativa equivalente:

```bash
G2B22_EXECUTE=1 bash /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b22_run_once.sh
```

(dopo normalizzazione LF se necessario sul wrapper)

---

## 12. STOP

Nessun tunnel. Nessuna query. Nessuna acquisizione.  
Auth G2B-22: **ancora valida e non consumata**.

---

## 13. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §13 (LF): `REPORT_BODY_SHA_PLACEHOLDER`
