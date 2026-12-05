# REPORT — G2B-18 Railway Production Target Identity Verification

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-18 — CONNESSIONE RAILWAY PRODUCTION E VERIFICA IDENTITÀ TARGET — NESSUNA ACQUISIZIONE MONGODB**  
Verdetto step: **PASS**  
MongoDB query / mongosh / `railway connect` / acquisizione: **NON ESEGUITI**

---

## 1. Autorizzazione e perimetro

Consentito ed eseguito: integrità runner/CLI · autenticazione Railway · metadati progetto/ambiente/servizio su **omnia-api / Production**.

Escluso e **non** eseguito: qualsiasi query MongoDB · mongosh · `load(agg)` · dump · `railway connect` (tunnel DB) · link/up/deploy · variabili secret · scritture remote · commit/push.

---

## 2. Baseline e hash verificati

| Artefatto | Atteso (G2B-17) | Osservato | Esito |
|-----------|-----------------|-----------|-------|
| Runner `/tmp/g2b_mongo_ro_run_v5_1_7.sh` | `3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805` | identico | **PASS** |
| Railway ELF CLI 5.77.1 | `78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b` | identico | **PASS** |
| Symlink runner/CLI | assenti sul path usato | OK | **PASS** |

SoT ID (da `identity_assert_v4`, non inventati):

| Campo | Valore |
|-------|--------|
| Project | `omnia-api` / `1b31e62e-7ba7-4082-b643-72d221ee7fbe` |
| Environment | `production` / `4d1606dc-6676-4b09-b088-7fececcd475b` |
| Service Mongo | `MongoDB` / `687fe570-6b09-40e5-957e-7fac91f5c93e` |
| Non selezionabile | `MongoDB-mkOx` / `2adc2011-…` |

---

## 3. Prerequisiti e autenticazione

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Auth Railway | `railway whoami` rc=0 | **PASS** |
| Token in env stampato | no (`RAILWAY_TOKEN_env_set=false`; config dir presente) | **PASS** |
| Segreti in output | leak_check negativi | **PASS** |

---

## 4. Comandi realmente eseguiti

CLI: path ELF pinnato (non PATH generico).

| # | Comando | rc | Note |
|---|---------|----|------|
| 1 | `railway --version` | 0 | locale |
| 2 | `railway whoami` | 0 | auth; email redacted in log |
| 3 | `railway list --json` | 0 | elenco progetti account |
| 4 | `railway status --project 1b31e62e-… --environment production --json` | 0 | sessione API sul target |
| 5 | `railway service list --project 1b31e62e-… --environment production --json` | 0 | servizi Production |

**Non** eseguiti: `railway connect`, `railway link`, `railway up`, `railway variable`, `mongosh`, runner operational live exec.

Artefatto scrubbed: `/tmp/g2b18-railway-identity/g2b18_identity_result.json`

---

## 5. Identità del target (acquisita)

| Campo | Valore verificato |
|-------|-------------------|
| Project name | `omnia-api` |
| Project ID | `1b31e62e-7ba7-4082-b643-72d221ee7fbe` |
| Environment name | `production` |
| Environment ID | **non restituito** nel JSON status parse (null) — nome Production confermato dal comando esplicito rc=0 |
| Service MongoDB | name `MongoDB` · id `687fe570-6b09-40e5-957e-7fac91f5c93e` (**match SoT**) |
| mkOx presente | sì (`MongoDB-mkOx`) · **non** selezionato |
| Servizio API | presente (`omnia-api` / `b68b446c-…`) · non usato come Mongo |
| Ambiguità MongoDB | **no** (esattamente 1 servizio `MongoDB`) |

Connessione: **Railway API metadata session** (`railway_api_connected=true`).  
**Non** tunnel MongoDB (`mongo_tunnel=false`).

---

## 6. Matrice test / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Integrità runner V5.1.7 | SHA integrale match | **PASS** |
| Integrità Railway CLI | path+SHA+ELF pin | **PASS** |
| Autenticazione | whoami rc=0, no secret dump | **PASS** |
| Progetto | nome+ID match SoT | **PASS** |
| Ambiente | `production` via status esplicito rc=0 | **PASS** |
| Servizio | MongoDB id match SoT; mkOx non scelto | **PASS** |
| Connessione Railway | status/service list API ok | **PASS** |
| Target omnia-api/Production | identity.target_ok | **PASS** |
| MongoDB query/acquisizione | nessuna | **PASS** |
| Scritture/modifiche remote | nessuna | **PASS** |

---

## 7. Conferme negative obbligatorie

- Query MongoDB: **nessuna**  
- `mongosh`: **non avviato**  
- `railway connect` (shell DB): **non eseguito**  
- Dump/export/snapshot: **nessuno**  
- Modifiche Railway/Mongo/config: **nessuna**  
- Commit/push/deploy: **nessuno**  
- Helper storici V5.1.4–V5.1.7: **non modificati**

---

## 8. Limiti

1. `environment_id` SoT (`4d1606dc-…`) **non** comparso nel JSON status parsato (campo null). L’ambiente è comunque vincolato dal flag `--environment production` con rc=0 e service list coerente.  
2. Auth via sessione CLI locale (`~/.railway`), non via `RAILWAY_TOKEN` env.  
3. Nessuna prova di tunnel TCP Mongo; solo identità Railway.

Questi limiti **non** invalidano l’identità progetto/env/servizio MongoDB.

---

## 9. Verdetto complessivo

**PASS**

Identità target Railway **omnia-api / production / MongoDB** (id SoT) verificata con CLI G2B-17 pinnata. Nessuna operazione MongoDB.

---

## 10. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §10 (LF): `f3491bdcb7194b2904063ea0b795485bf90335f74288364e180baae9fed3e293`

---

## 11. STOP FINALE

G2B-18 concluso.  
Non avviare G2B-19.  
Non eseguire query/acquisizioni MongoDB.  
Attendere decisione Founder.
