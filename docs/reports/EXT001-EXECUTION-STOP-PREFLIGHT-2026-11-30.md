# EXT-001 — STOP preflight (autorizzazione recepita, dump NON eseguito)

**Data:** 2026-11-30 Europe/Rome (UTC 14:55 circa)  
**SoT procedura:** `docs/ops/FOUNDER-AUTH-REQUEST-COMMERCIAL-MONGO-COPY.md` @ `cddcff9`  
**Mandato:** autorizzazione Founder a Cursor per EXT-001 (Mongo + media + cifratura + verifiche + spazio); esclusi scheduler freeze, mutate dati, restart/deploy, restore, EXT-002/003, creazione bucket R2.  
**Regola applicata:** se un controllo preliminare fallisce → **ferma**, spiega, **non aggirare**.

---

## Esito

| Voce | Stato |
|------|--------|
| Autorizzazione EXT-001 | **Receputa** (questo ciclo) |
| Dump Mongo commerciale | **NON eseguito** |
| Copia media | **NON eseguita** |
| Cifratura / upload | **NON eseguiti** |
| Workaround tentati | **Nessuno** |

---

## Controlli preliminari falliti (bloccanti)

| # | Controllo § doc | Esito | Dettaglio (senza segreti) |
|---|-----------------|-------|---------------------------|
| 1 | Destinazione A1 R2 (`omnia-dr-commercial`) | **FAIL** | Bucket non creato; credenziali R2/Cloudflare **assenti** nel vault agent (`CLOUDFLARE_*`, `R2_*` ABSENT). Creazione bucket **esclusa** dal mandato. |
| 2 | Bridge A2 disco Founder cifrato | **FAIL** | Root Cloud Agent = `ext4` non cifrato (no LUKS/FileVault). §4.3 richiede OUTDIR su volume già cifrato come controllo primario. |
| 3 | URI Mongo **commerciale** | **FAIL** | `MONGO_URL` in `backend/.env` = host **locale** (`localhost`-class, porta 27017). Nessun URI commerciale in process env. `railway whoami` → **Unauthorized** (token presente ma non valido/autorizzato alla risorsa). Usare il Mongo locale sarebbe dump **dogfood/errato**, non EXT-001. |
| 4 | Media §4.1 `/app/.media` commerciale | **FAIL** | Nessun mount commerciale; accesso volume API previsto Founder (SFTP/volume browse), non disponibile a questo agent senza Railway funzionante. |
| 5 | Misure spazio §4.2 (`db.stats` + `du` media) | **FAIL** | Impossibili senza accesso Mongo/media commerciali. `df` locale OK (~231 GB liberi) ma **non** sostituisce le misure sul target reale. |
| 6 | Cifratura `age` | **WARN** | Binario `age` assente; `gpg` presente (ammesso dal doc). Non bloccante da solo. |

**Nota SoT:** il documento @ `cddcff9` indica ancora **Esecutore = Founder — non Cloud Agent** e §9 Stop Cursor. Il mandato di questo turno ha chiesto a Cursor di eseguire; i fail sopra restano indipendenti da quel cambio di esecutore.

---

## Cosa NON è stato fatto (conferma confini)

- Nessun `mongodump` / `mongosh` verso commerciale  
- Nessuna lettura/scrittura dati commerciali  
- Nessun blocco scheduler / fsyncLock  
- Nessun restart, deploy, restore  
- Nessuna creazione bucket R2 / token  
- Nessun EXT-002 / EXT-003  

---

## Sblocchi minimi per riprendere (Founder)

1. **URI commerciale** raggiungibile dall’esecutore scelto (Founder laptop **oppure** token Railway valido + auth esplicita a leggere Variables senza leak in chat).  
2. **Accesso read-only** al volume media API (`LOCAL_STORAGE_ROOT`).  
3. **Destinazione:** creare `omnia-dr-commercial` (A1) **con auth dedicata**, **oppure** accettare A2 solo su disco Founder già cifrato (non questa VM).  
4. Compilare numeri §4.2 (`dataSize`/`storageSize`, `du` media, `df` OUTDIR) e confermare `df` ≥ need+30%.  
5. Chiave `age`/`gpg` Founder offline (recipient) — mai in repo.  
6. Aggiornare SoT: se l’esecutore resta Cursor, riga esplicita che sostituisce «non Cloud Agent»; altrimenti eseguire dal laptop Founder come da doc.

---

## Aggiornamento media (post-misure Founder, 2026-11-30)

| Voce | Stato |
|------|--------|
| `STORAGE_BACKEND` | **local** (verificato Founder) |
| `/app/.media` | **0 file**, 204 KB |
| Mongo size | ≈ **10,92 MB** |
| Copertura media vs dump | Vedi `EXT001-MEDIA-COVERAGE-FINAL-VERDICT-2026-11-30.md` → **A sufficiente**; B opzionale vuoto; C no |
| Blocco exec Cursor | **Invariato** (URI commerciale / A1|A2 / Railway token) — **non** più bloccato da “dove sono le foto sul disco” |

## Verdetto

**STOP-PREFLIGHT (esecuzione Cursor).** EXT-001 autorizzata, dump **non** eseguito da agent.  
Media locale: dubbio path **chiuso** per lo stato attuale (local + 0 file).  
Prossimo passo: Founder esegue checklist BitLocker/tool in `docs/ops/EXT001-A2-WINDOWS-BITLOCKER-RUNBOOK.md`, poi **nuova** firma esecuzione A2. Auth Cursor precedente **non** basta.
