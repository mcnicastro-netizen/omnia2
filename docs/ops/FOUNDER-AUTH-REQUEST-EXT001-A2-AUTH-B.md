# RICHIESTA AUTORIZZAZIONE — EXT-001 A2 **Auth B** (Dump Mode B)

**Stato:** Auth B **AUTORIZZATA** (firma Founder chat · §9 @ `4f5945e`) · esecuzione **PASS CON LIMITAZIONI** (2026-12-02 · PC Founder + WSL2 + VeraCrypt) · intermedio Cloud **STOP wrong host** (2026-12-01)  
**Report esito:** `docs/reports/EXT001-A2-AUTH-B-RESULT-2026-12-02.md`  
**Report STOP intermedio:** `docs/reports/EXT001-A2-AUTH-B-EXEC-STOP-WRONG-HOST-2026-12-01.md`  
**Data redazione:** 2026-12-01 Europe/Rome · **Aggiornamento stato:** 2026-12-02 (A3-DOC)  
**Prerequisito:** Auth A **PASS** — `docs/reports/EXT001-A2-AUTH-A-RESULT-2026-12-01.md`  
**SoT operativo:** `docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` **v1.4 FINAL**  
**Mandato:** autonomo e circoscritto — **solo** dump + verifica archivio.  
**Non rifare Auth A.**

---

## 1. Cosa Auth A ha già dimostrato (non ripetere)

| Voce | Evidenza Auth A |
|------|-----------------|
| Progetto | `omnia-api` |
| Environment | `production` |
| Servizio Mongo | **`MongoDB`** via `${{MongoDB.MONGO_URL}}` su `omnia-api` (non `MongoDB-mkOx`) |
| Versione | **8.0.38** |
| Topologia | **standalone** |
| Database | `omnia` · **57** collection |
| dataSize | **10 768 436** byte |
| Tunnel | Aperto e **chiuso**; sole letture |

**Conclusione:** identità e raggiungibilità del Mongo commerciale corretto sono **chiuse**. Auth B parte da qui.

---

## 2. Obiettivo Auth B (unico)

Ottenere una **copia materiale off-box** del DB `omnia` (Mode B) **dentro** il volume VeraCrypt già preparato:

`D:\OMNIA-DR\omnia-ext001.hc` → montato come `V:` → archive gzip + SHA-256 locale + dryRun **solo** su Mongo locale `:27018` + MANIFEST → dismount.

Esito atteso massimo: **PASS-P0 (L1–L3)**.  
**Non** è L4 / PIT / DR certificato / restore drill.

---

## 3. Accettazione esplicita del limite Mode B (obbligatoria in firma)

Su MongoDB **standalone** con scritture concorrenti (scheduler non fermati):

- `mongodump` **non** garantisce una fotografia point-in-time coerente tra tutte le 57 collection;
- **no `--oplog`** · Mode A **non** applicabile;
- L1∧L2∧L3 **≠** L4.

Firmare Auth B = **accettare consapevolmente** il gap di consistenza cross-collection.

Fascia oraria consigliata (mitigazione debole, non chiude L4): fuori 02:30–04:45 UTC (trash/orphan).

---

## 4. Esecutore e perché

| Ruolo | Responsabilità |
|-------|----------------|
| **Founder su PC Win10 Home** | Esecutore operativo Auth B (mount `V:`, dump, SHA, dryRun, MANIFEST, dismount) |
| Cursor Cloud | **Non** avvia il dump in questo documento; **non** monta Toshiba da remoto |

Motivo: la destinazione A2 è il container VeraCrypt sul Toshiba del Founder. Auth A (solo tunnel+mongosh) poteva girare in Cloud; Auth B **no**, senza mount locale di `V:`.

---

## 5. Operazioni autorizzate **se** si firma (perimetro chiuso)

1. Mount **solo** `D:\OMNIA-DR\omnia-ext001.hc` → `V:` (removable) · TEMP/TMP = `V:\tmp`.  
2. Riapertura tunnel:  
   `railway connect MongoDB --project <UUID> --environment production --tunnel-only -P 27017`  
   (stesso servizio Auth A — **senza** ripetere il preflight identità).  
3. `mongodump --host 127.0.0.1 --port 27017 … --db omnia --gzip --archive=V:\…` (57 collection, **senza** exclude).  
4. Verifica L1 (exit 0 · size > 0 · path **esclusivamente** sotto `V:`).  
5. **Chiudere il tunnel** prima di ogni verifica post-dump.  
6. **SHA-256** calcolato **localmente** sul file archivio in `V:\` · **nessuna** connessione al database.  
7. **dryRun obbligatorio** contro Mongo **locale** temporaneo `127.0.0.1:27018` · dbpath su **C:** (`%LOCALAPPDATA%\…`) · **mai** su `V:` · archive letto da `V:` senza sovrascrittura.  
8. Se il dryRun locale **non** è fattibile → **STOP** Auth B a L1+SHA (documentare) · **nessun** dryRun via tunnel/commerciale senza **nuova** autorizzazione.  
9. MANIFEST.json senza segreti · dismount `V:`.  
10. Opzionale (non Auth C): copia del file `.hc` smontato su secondo supporto.

### Credenziali — correzione rispetto al residuo Auth A

In Auth A la password mongosh è comparsa brevemente negli **argomenti di processo**.  
Per Auth B è **obbligatorio** evitare password su argv:

- preferire prompt interattivo (`mongodump` / `mongosh` senza `--password` in linea di comando), **oppure**
- variabile d’ambiente di sessione non echo-ata, mai stampata, `Remove-Item Env:…` a fine;
- **vietato** loggare URI, password, output tunnel grezzo.

---

## 6. Divieti assoluti (anche con Auth B firmata)

- Auth C / restore reale (locale o commerciale)  
- `mongorestore` **senza** `--dryRun`  
- dryRun contro Mongo **commerciale** / tunnel (richiede auth dedicata, non inclusa)  
- Scritture sul DB commerciale · sovrascrittura dell’archivio su `V:`  
- Snapshot Railway · mutate variabili/servizi · `railway link` / `up` / deploy / restart / rollback  
- Formattare `D:` · ricreare/sovrascrivere `omnia-ext001.hc`  
- Cancellare l’unica copia L1 PASS  
- Dump su path fuori `V:`  
- age / R2 / A1 in questo mandato  
- Procedere automaticamente ad Auth C dopo PASS  

---

## 7. STOP immediati

- `$RailMongo` ≠ `MongoDB` o tentativo di usare `MongoDB-mkOx`  
- Free su `V:` &lt; 100 MB  
- `mongodump` exit ≠ 0 o archive size 0  
- Archive &gt; 100 MB con dataSize Auth A ~11 MB → STOP investigare (**non** cancellare)  
- dryRun locale `:27018` non avviabile → **STOP** (no fallback commerciale)  
- dryRun senza `--host 127.0.0.1 --port 27018` espliciti  
- Tunnel ancora aperto durante SHA/dryRun  
- Qualsiasi scrittura sul DB commerciale oltre la lettura del dump  
- Impossibilità di montare il container esistente senza ricrearlo  

---

## 8. Deliverable obbligatori post-esecuzione (se autorizzata)

| Artefatto | Dove |
|-----------|------|
| `omnia-commercial-*.archive.gz` | `V:\omnia-dr\p0-…\` |
| `*.archive.gz.sha256` | stesso dir |
| `mongodump.exit` | stesso dir |
| `MANIFEST.json` (`consistency=non_PIT_standalone`, `l4=false`) | stesso dir |
| Report breve PASS/FAIL Auth B | `docs/reports/` (dopo esecuzione) |

Nessun secret nel report.

---

## 9. Testo di autorizzazione (modello — **non** firmato qui)

Copiare **alla lettera** se il Founder concede Auth B:

```
OMNIA — AUTORIZZAZIONE ESPLICITA AUTH B — EXT-001 A2

Il Founder autorizza l'esecuzione di Auth B — Dump Mode B, secondo
docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md v1.4 FINAL e
docs/ops/FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md.

Prerequisito: Auth A PASS (2026-12-01) — non ripetere Auth A.

Consentito esclusivamente:
- mount di D:\OMNIA-DR\omnia-ext001.hc come V: (senza format/ricreazione);
- tunnel railway connect MongoDB --project <UUID> --environment production --tunnel-only -P 27017;
- mongodump --host 127.0.0.1 --port 27017 --db omnia --gzip --archive esclusivamente su V:\;
- chiusura tunnel prima di ogni verifica post-dump;
- SHA-256 calcolato localmente sul file archivio in V:\ — nessuna connessione al database;
- mongorestore --dryRun solo contro Mongo locale temporaneo 127.0.0.1:27018,
  dbpath temporaneo su C: (mai su V:), host/port espliciti; archive letto da V:\ senza sovrascrittura;
- se dryRun locale non fattibile: STOP — nessun dryRun/collegamento al Mongo commerciale
  senza nuova autorizzazione esplicita;
- MANIFEST; dismount V:.

Verifica: nessun restore reale; nessuna scrittura sul database commerciale;
nessuna sovrascrittura dell'archivio.

Accetto esplicitamente: Mode B su standalone = non-PIT cross-collection; L4 non dimostrabile.

VIETATO: Auth C/restore; mongorestore non-dryRun; dryRun via tunnel o Mongo commerciale;
snapshot; mutate Railway; deploy; format D:; overwrite .hc; cancellare unica copia L1 PASS;
password su argv di processo; qualsiasi operazione oltre il perimetro sopra.

Esecutore: Founder su PC Windows + Toshiba.
```

---

## 10. Decisione richiesta al Founder

| Opzione | Effetto |
|---------|---------|
| **Firmare** il testo §9 | Autorizza **solo** Auth B come sopra |
| **Non firmare** | Dump resta STOP; Auth A PASS resta valido |
| Differire | Nessuna azione |

**Cursor non avvia il dump** finché il testo §9 non è firmato dal Founder in chat/registro.
