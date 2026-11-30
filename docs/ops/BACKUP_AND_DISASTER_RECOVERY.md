# Backup e Disaster Recovery — OMNIA

**Commit di riferimento:** branch di lavoro post-incidente · aggiornato 2026-11-30 (Europe/Rome)  
**Obiettivi iniziali:** RPO ≤ 24h · RTO 4–8h · destinazione indipendente · cifratura · checksum · test restore periodici  

---

## 1. Distinzioni obbligatorie

| Meccanismo | Cosa protegge | Cosa **non** è |
|------------|---------------|----------------|
| Volume Railway `mongodb-volume` | Persistenza disco del servizio | Backup off-site / point-in-time |
| Snapshot / backup plugin Railway | Copia gestita piattaforma | Automaticamente verificata / replica |
| Secondo servizio `MongoDB-mkDx` | Istanza separata (uso NON VERIFICATO) | Replica del DB `omnia` |
| Backup applicativo JSONL | Subset `BACKUP_COLLECTIONS` + media su `BACKUP_ROOT` | Dump Mongo completo |
| `mongodump` off-box | Copia logica completa DB | Attivo in produzione senza auth Founder |

---

## 2. Stato osservato (commerciale) — NON PASS

- Unico backup UI Mongo principale ~16 giorni.  
- Programmazione automatica **non** visibile.  
- Secondo Mongo con backup ~15 giorni — **nessuna prova** di replica.  
- Capacità volume 5 GB US East.  
- RPO attuale effettivo: **>> 24h** → **G3 NON PASS**.  
- **DEC-2 PASS (2026-11-30):** mongod **8.0.38** · topologia **standalone** (`setName` assente) · DB `omnia` · **57** collection. Mode A (`--oplog`) **non** disponibile senza cambio topologia.  
- Bak app codice: **51** collection in `BACKUP_COLLECTIONS` < 57 → JSONL **non** completo.  
- Direzione DR: strategia **D ibrida** (dump B off-box + snapshot C + restore drill) — **raccomandata / non certificata** (`docs/reports/DEC2-DR-STRATEGY-DECISION-2026-11-30.md`).  
- Piano definitivo (consistenza L1–L4, costi, sequenza EXT-001/002/003): `docs/reports/OMNIA-DR-FINAL-ARCHITECTURE-AND-EXECUTION-PLAN.md` — verdetto: backup completo **FAIL** · restore **NON DIMOSTRATO**.  
- Recuperabilità servizio + media + anti-wipe + runbook: `docs/reports/OMNIA-DR-COMPLETE-RECOVERY-AND-GTM-READINESS.md` — snapshot Railway **non** isolabile in prod; dump off-box prioritario; media fuori dal solo `mongodump`.

---

## 3. Backup applicativo (codice)

**Job:** `apps.immoweb.backup_job` · scheduler 24h · root `BACKUP_ROOT` (default `/app/data/backups`).

**Scope:** `backend/apps/immoweb/backup_scope.py` → `BACKUP_COLLECTIONS`.

### Incluso (esempi)

Properties, media, CRM base, wallet/credit, modulistica, video, VS jobs, B2C favorites/purchases, dogfood B04 collections.

### Gap noti rispetto a un DR completo (da colmare in codice + dump Mongo)

| Area | Collection tipiche | Nel bak app? |
|------|-------------------|--------------|
| MLS / Deal / Visit / Chat | `deals`, `mls_collaborations`, `mls_visits`, `mls_chat_*` | Storicamente **escluse** / da allineare |
| Audit sicurezza | `security_events` | Tipicamente **fuori** scope dump app |
| Catalogo portali | `publishing_catalog` | Di sistema; seed può ripopolare |
| Draft AI | `ai_client_import_drafts` | Verificare inclusion |

**Regola:** il bak app **non** sostituisce `mongodump` completo del DB `omnia`.

### Verifica BACKUP_ROOT persistente

Su Railway: se `BACKUP_ROOT` punta a filesystem ephemeral del servizio API, i dump **si perdono** al redeploy.  
Verificare che esista volume dedicato o destinazione esterna. **Stato commerciale: NON VERIFICATO senza accesso Variables.**

---

## 4. Procedura backup completa (target)

1. **Primario:** `mongodump` compresso off-box + SHA-256 (vedi `FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` **v2** — destinazione R2 WEUR o disco Founder; Mode B non-PIT se standalone).  
   Pre-firma: `docs/reports/EXT001-PRE-SIGN-VERIFICATION-2026-11-30.md`.  
2. **Secondario:** backup plugin Railway con schedule ≤ 24h (richiede auth Founder).  
3. **Terziario:** bak applicativo su storage persistente + retention.  
4. Alert se ultimo backup > RPO.  
5. Test restore mensile su ambiente isolato.

---

## 5. Procedura restore (isolata)

1. Provisionare Mongo **non commerciale**.  
2. `mongorestore --gzip --archive=... --nsInclude='omnia.*'` verso DB di prova.  
3. Verificare conteggi collection + smoke API contro quel DB.  
4. Solo dopo drill riuscito documentare RTO osservato.  
5. **Mai** usare commerciale come primo target di prova.

---

## 6. Procedura verifica (PASS criteri)

Backup = PASS solo se:

1. Comando completato **e**  
2. Checksum valido **e**  
3. Archive leggibile / dry-run restore OK **e**  
4. Conteggio collection/documenti coerente **e**  
5. Almeno un restore isolato dimostrato (drill).

Exit code 0 da solo = **NON PASS**.

---

## 7. Incident response (estratto)

1. Freeze evidenze (log, digest, deploy id).  
2. **Copia fresca** (auth Founder) prima di rollback.  
3. Non restart “per sicurezza” se spegne scheduler in modo non controllato / rischia seed.  
4. Classificare impatto dati (PROVATO / NON VERIFICATO).  
5. Decisione Founder: hold / rollback pianificato / altro.

---

## 8. Checklist DR operativa

- [ ] Dump off-box < 24h  
- [ ] Checksum + MANIFEST senza segreti  
- [ ] Schedule Railway ≤ 24h  
- [ ] BACKUP_ROOT su volume persistente  
- [ ] Drill restore isolato documentato  
- [ ] Contatti / runbook accessibili  
- [ ] G3 aggiornato solo con evidenza  

---

## 9. Autorizzazioni

Attivazione storage a pagamento, snapshot Railway commerciali, dump commerciale: **sempre** via registro in `EXTERNAL-OPERATIONS-AUTH-REGISTRY.md`.
