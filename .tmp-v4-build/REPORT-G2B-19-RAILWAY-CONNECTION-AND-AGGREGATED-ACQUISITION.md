# REPORT — G2B-19 Railway Connection + Aggregated Acquisition

Data: 2026-12-04  
Incarico: **unico**, due fasi con checkpoint autorizzativo obbligatorio  
Verdetto FASE A: **FAIL** (connessione tecnica tunnel non dimostrata)  
Verdetto FASE B: **NON ESEGUITA** (autorizzazione G2B-19B assente + FASE A non superata)  
Verdetto complessivo G2B-19: **FAIL** (acquisizione non eseguita)  
MongoDB query / mongosh / `load(agg)` / dump / acquisizione: **NON ESEGUITI**

---

## 1. Autorizzazioni e perimetri

| Fase | Copertura | Stato |
|------|-----------|-------|
| FASE A | Autorizzazione G2B-18 (target + connessione tecnica necessaria), ripresa in G2B-19 | **Eseguita** · esito **FAIL** su tunnel |
| FASE B | Richiede formula esatta G2B-19B | **Non autorizzata** · **non eseguita** |

Consentito in FASE A ed eseguito: integrità artefatti · auth Railway · riconferma `omnia-api` / `production` / `MongoDB` · un solo tentativo `railway connect MongoDB --tunnel-only` (senza client DB).

Escluso e **non** eseguito: mongosh · query/comandi MongoDB · `load(agg)` · dump · variabili secret · link/up/deploy · retry/workaround post-fallimento · FASE B · commit/push · Toshiba/DR.

---

## 2. Baseline e hash verificati

| Artefatto | Atteso | Osservato | Esito |
|-----------|--------|-----------|-------|
| Runner V5.1.7 `/tmp/g2b_mongo_ro_run_v5_1_7.sh` | `3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805` | identico | **PASS** |
| Railway ELF CLI 5.77.1 | `78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b` | identico | **PASS** |
| Scrubber V5.1.4 | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | identico | **PASS** |
| Runner V5.1.4 | `a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd` | identico | **PASS** |
| Runner V5.1.5 | `577f776d13e30aa3e4c42b7559721cbb48c45e7e4ed4d2dc143cfa126ad1d312` | identico | **PASS** |
| Runner V5.1.6 | `cc5c4929009221de7ada0a34ee41326548f6f6fceab8d947b877700b835ceb0e` | identico | **PASS** |

SoT ID (non inventati; riconfermati):

| Campo | Valore |
|-------|--------|
| Project | `omnia-api` / `1b31e62e-7ba7-4082-b643-72d221ee7fbe` |
| Environment | `production` / `4d1606dc-6676-4b09-b088-7fececcd475b` (**match** in list JSON) |
| Service Mongo | `MongoDB` / `687fe570-6b09-40e5-957e-7fac91f5c93e` |
| Non selezionato | `MongoDB-mkOx` / `2adc2011-…` (presente) |

Riferimenti: report G2B-13…G2B-18 e `g2b18_identity_result.json`.

---

## 3. Esito FASE A — connessione e verifica operativa

### 3.1 Controlli preliminari (PASS)

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Auth Railway | `railway whoami` rc=0 · email redacted | **PASS** |
| Project | nome+ID SoT via `list --json` | **PASS** |
| Environment | `production` + env ID SoT da list edges | **PASS** |
| Service | esattamente 1× `MongoDB` id SoT; mkOx non selezionato | **PASS** |
| Deploy Mongo | `status=SUCCESS` · replicas running=1 | **PASS** (metadato) |

### 3.2 Canale tecnico (FAIL)

Metodo scelto per dimostrare raggiungibilità **senza** avviare mongosh né interrogare dati:

```text
railway connect MongoDB \
  --project 1b31e62e-7ba7-4082-b643-72d221ee7fbe \
  --environment production \
  --tunnel-only \
  -P 27118
```

| Prova | Risultato |
|-------|-----------|
| Processo avviato | sì |
| Exit code | **1** (early exit) |
| Porta locale in ascolto | **no** |
| TCP connect `127.0.0.1:27118` | **no** |
| mongosh | **non invocato** |
| Query / load(agg) | **nessuna** |
| Retry | **nessuno** (fail-closed) |
| Output raw persistito | **no** (scrub + discard) |

Stderr sanificato (nessun URI/secret):

```text
Using SSH key from file /home/omnia/.ssh/id_ed25519.pub: omnia-authb-wsl
Timed out waiting for the SSH tunnel to become ready on 127.0.0.1
```

Interpretazione: CLI autenticata e target corretti; il tunnel SSH Railway verso il servizio MongoDB **non** è diventato pronto entro il timeout del client. Nessun workaround (`--no-ssh`, secondo tentativo, mongosh) è stato tentato.

### 3.3 Criterio FASE A

| Requisito | Esito |
|-----------|-------|
| Autenticazione verificata | PASS |
| Target Production non ambiguo | PASS |
| Connessione tecnica al servizio dimostrata | **FAIL** |
| Nessuna query/acquisizione | PASS |
| Nessuna modifica remota | PASS |
| Nessun segreto esposto negli artefatti | PASS |

**Verdetto FASE A: FAIL**

---

## 4. Checkpoint Founder — FASE B bloccata

**STOP ASSOLUTO sulla FASE B.**

Acquisizione aggregata: **non eseguita**.

Formula richiesta (solo dopo FASE A superata o decisione Founder esplicita sul percorso):

```text
OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-19B — UNA SOLA ACQUISIZIONE AGGREGATA MONGODB PRODUCTION READ-ONLY CON RUNNER V5.1.7 — TARGET OMNIA-API / PRODUCTION / MONGODB
```

Avviso operativo: con FASE A in FAIL sulla connessione, **non** è appropriato autorizzare la FASE B finché il canale tunnel/connect non è dimostrabile. L’incarico G2B-19 e la FASE A **non** costituiscono consenso alla FASE B.

---

## 5. Esito FASE B

**NON ESEGUITA**

- Autorizzazione G2B-19B: assente  
- Runner acquire: non avviato  
- Output aggregato: assente  
- Marker / gate acquire: n/a  

---

## 6. Comandi realmente eseguiti

CLI: path ELF pinnato G2B-17 (non PATH generico).

| # | Comando | rc | Classe |
|---|---------|----|--------|
| 1 | `railway --version` | 0 | locale |
| 2 | `railway whoami` | 0 | auth |
| 3 | `railway list --json` | 0 | metadati |
| 4 | `railway status --project … --environment production --json` | 0 | metadati |
| 5 | `railway service list --project … --environment production --json` | 0 | metadati |
| 6 | `railway connect MongoDB --project … --environment production --tunnel-only -P 27118` | **1** | connessione tecnica (fallita) |

**Non** eseguiti: `mongosh` · `load(agg)` · runner operational acquire · `railway variable` · `link`/`up`/`deploy` · secondo tentativo connect · `--no-ssh`.

Evidenza scrubbed:  
`/tmp/g2b19-fase-a/g2b19_fase_a_result.json`  
staging: `.tmp-v4-build/g2b19_fase_a_result.json`  
SHA-256 evidenza: `a45a2cbfa4c92ab1e2dc51524d8c0b0a6d36208e6d5f96e9ef7abbf1ff31be4d`

---

## 7. Matrice test / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Integrità CLI | SHA-256 ELF match G2B-17 | **PASS** |
| Integrità runner V5.1.7 | SHA-256 match | **PASS** |
| Integrità helper/scrubber | scrub V5.1.4 SHA match; storici V5.1.4–6 preservati | **PASS** |
| Autenticazione Railway | whoami rc=0, no secret dump | **PASS** |
| Project ID | `1b31e62e-…` verificato | **PASS** |
| Environment | nome `production` + ID `4d1606dc-…` da list | **PASS** |
| Service ID | `687fe570-…` verificato; mkOx non scelto | **PASS** |
| Connessione tecnica | tunnel-only rc=1 · SSH timeout · no listen/TCP | **FAIL** |
| Gate autorizzativo FASE B | non armato / non eseguito | **N/A (bloccato)** |
| Autorizzazione G2B-19B | assente | **FAIL/ABSENT** |
| Esecuzione aggregata | nessuna | **PASS_NONE** |
| Marker scrubbed | n/a | **N/A** |
| Completezza output acquire | n/a | **N/A** |
| Integrità output acquire | n/a | **N/A** |
| Segreti | scan negativo su evidenza persistita | **PASS** |
| Scritture remote | nessuna | **PASS_NONE** |
| Acquisizioni aggiuntive | nessuna | **PASS_NONE** |
| Retry | nessuno dopo FAIL tunnel | **PASS_NONE** |
| Artefatti storici | hash V5.1.4–7 invariati | **PASS** |

Legenda fasi: righe identity/auth = FASE A; acquire = FASE B (non corsa).

---

## 8. Conferme negative obbligatorie

- Query MongoDB: **nessuna**  
- mongosh: **non avviato**  
- `load(agg)` / dump / export: **nessuno**  
- Acquisizione aggregata: **non eseguita**  
- Modifiche Railway/Mongo/config: **nessuna**  
- Retry connect: **nessuno**  
- Commit/push/deploy: **nessuno**  
- Helper/runner storici: **non modificati**

---

## 9. Limiti e blocchi

1. **Blocco primario:** `railway connect … --tunnel-only` fallisce con timeout SSH su `127.0.0.1` (chiave locale referenziata `omnia-authb-wsl`). Canale tunnel non pronto → FASE A non dimostrabile.  
2. Nessun secondo tentativo né path alternativo (`--no-ssh`, mongosh handshake) per rispetto fail-closed.  
3. Il runner V5.1.7 resta con `REMOTE_CONNECT_BLOCKED` per exec automatica; FASE A ha usato CLI diretta controllata, non ha modificato il runner.  
4. FASE B non avviabile senza G2B-19B **e** senza canale operativo dimostrabile.

---

## 10. Verdetto complessivo

**FAIL**

- Target Railway **omnia-api / production / MongoDB** riconfermato.  
- Connessione tecnica al servizio **non** dimostrata (SSH tunnel timeout).  
- Acquisizione aggregata **non** eseguita.  
- Nessuna violazione di perimetro MongoDB/secret/scrittura.

G2B **non** è chiuso.

---

## 11. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §11 (LF): `d52b7fc937ed79eb845a6b7620317c1bf079e862d637656e8d2005aca86b2c3f`

---

## 12. STOP FINALE

- Fermarsi.  
- Non avviare FASE B.  
- Non eseguire query/acquisizioni MongoDB.  
- Non restore / Toshiba / duplicazioni.  
- Non commit/push/merge/deploy.  
- Attendere decisione Founder sul blocco tunnel e su eventuale nuova autorizzazione circoscritta.
