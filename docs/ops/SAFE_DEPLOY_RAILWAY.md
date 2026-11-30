# Safe Deploy Railway — OMNIA

**Scopo:** eliminare il rischio di omonimia `omnia-api` (commerciale) vs staging.  
**Incidente 2026-11-30:** `railway up` da vault agent con `RAILWAY_PROJECT_ID` commerciale → deploy accidentale.

---

## 1. Identità ambienti (pin)

| Ruolo | Project name | Project ID | Note |
|-------|--------------|------------|------|
| Staging E2E (allowlist) | `omnia-api-staging` | `23ad930c-5061-4d8a-924c-30796f6d80d2` | Host FE/API pin in `scripts/d7_e2e/config.py` |
| Commerciale | `omnia-api` | **bloccato** negli script agent | Non usare vault agent per deploy |

DB staging canonico: `omnia_staging_e2e` (non `omnia`).

---

## 2. Script obbligatorio per agent / CI staging

```bash
bash scripts/railway-safe-deploy-staging.sh --check-only
# solo dopo check OK e autorizzazione staging:
bash scripts/railway-safe-deploy-staging.sh
```

Lo script:

1. **Allowlist** project ID staging.  
2. **Blocco** project name esatto `omnia-api` e ID commerciali noti.  
3. Verifica environment / service prima di upload.  
4. **Stop** se ambiguità.  
5. Non legge il vault come unica verità senza confrontare allowlist.

`scripts/railway-deploy.sh` resta legacy e **non esegue link/up** senza uno di:

- `OMNIA_ALLOW_STAGING_DEPLOY=1` **e** `RAILWAY_PROJECT_ID` = pin staging, oppure  
- `OMNIA_ALLOW_COMMERCIAL_DEPLOY=1` (solo Founder, post-G1).

Default senza flag → exit 42. Preferire sempre `railway-safe-deploy-staging.sh`.

---

## 3. Checklist pre-deploy (staging)

- [ ] Project ID == `23ad930c-5061-4d8a-924c-30796f6d80d2`  
- [ ] Project name == `omnia-api-staging`  
- [ ] Environment atteso (staging / non `produzione` commerciale)  
- [ ] `DB_NAME` / Mongo host marker staging (`mongodb-fk03` o pin D7)  
- [ ] Nessuna variabile punta a Mongo commerciale / DB `omnia` prod  
- [ ] Account sintetici  
- [ ] Stripe Test  
- [ ] Email intercettate / disabilitate  
- [ ] Commit SHA == immagine attesa  
- [ ] Autorizzazione staging registrata  

---

## 4. Checklist pre-deploy (commerciale) — solo Founder

- [ ] Copia fresca Mongo verificata (G1)  
- [ ] Auth esplicita Founder per **quel** commit  
- [ ] `OMNIA_ALLOW_COMMERCIAL_DEPLOY=1` deliberato  
- [ ] Digest post-deploy confrontato  
- [ ] Nessun agent con vault commerciale attivo  

---

## 5. Divieti

- Non usare Railway CLI senza verifica identità target.  
- Non assumere `main` = staging.  
- Non assumere staging = produzione.  
- Non fare rollback commerciale prima di G1.  
