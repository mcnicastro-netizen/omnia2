# EXT-001 — Runbook A2 · Windows 10 Home + VeraCrypt (Toshiba)

**Versione:** **1.4 FINAL** · 2026-12-01 Europe/Rome  
**Baseline precedente:** v1.3.1 @ `b7cb330`  
**Esecutore operativo (futuro):** Founder · **non** Cloud Agent  

| Questo documento è | Questo documento **non** è |
|--------------------|----------------------------|
| Runbook completo e verificabile per decisione Founder | Autorizzazione Auth A / B / C già concessa |
| Tre gate: **Auth A** · **Auth B** · **Auth C** (modelli futuri) | Certificazione L4 / PIT / DR indipendente dal Toshiba |
| Comandi PowerShell completi inline | Permesso a `railway link` / `up` / deploy / merge |

**Stato auth (ora):** Auth A = **PASS** (2026-12-01 · report `EXT001-A2-AUTH-A-RESULT-2026-12-01.md`) · Auth B = **non concessa** · Auth C = **non concessa**.  
Auth A PASS ≠ Auth B ≠ Auth C.

---

## Indice

| § | Contenuto | Auth richiesta |
|---|-----------|----------------|
| 0 | Stato Founder (non rifare) | nessuna |
| 1 | Architettura (VeraCrypt only; layer DR) | nessuna |
| 2 | Spazio 512 MB + soglie | nessuna |
| 3 | Sicurezza Windows (mitigabile / residuo / STOP) | nessuna |
| 4 | Prep PC + installer MSI/EXE | nessuna |
| 5–6 | Mount `V:` + TEMP (solo percorso dump) | prima di Auth B |
| 7–9 | Identità Railway/Mongo + tunnel + mongosh RO | **Auth A** |
| 10–13 | Dump + verify + MANIFEST + dismount | **Auth B** |
| 14 | Checklist A / Auth A / Auth B | — |
| 15 | Modelli Auth A / B / C | — |
| 16 | Matrice + verdetto documentale | — |

---

## 0. Stato reale già preparato — NON rifare / NON montare in questo ciclo agent

| Voce | Valore |
|------|--------|
| OS | Win10 Home 22H2 · build **19045.6466** · ESU → 2027-10-12 |
| VeraCrypt | **1.26.31** installato · autenticità installer **non** ancora confrontata con fonte ufficiale (§4.1) |
| Toshiba `D:` | NTFS · ~3,63 TB liberi · **non** formattato · **non** toccato da Cursor |
| Contenitore | `D:\OMNIA-DR\omnia-ext001.hc` · **512 MB** · AES · SHA-512/PBKDF2 · interno **NTFS** · **vuoto di backup** (nessun dump) |
| Mongo noto (DEC-2 / Founder) | `omnia` · standalone **8.0.38** · **57** coll. · ≈ **10,92 MB** |
| Media | `STORAGE_BACKEND=local` · `/app/.media` **0 file** |
| Servizi Railway Mongo | Due: `MongoDB` e `MongoDB-mkOx` (docs storici: mkDx) — Auth A 2026-12-01: reference `omnia-api` → **`MongoDB`** · **PASS** |

**Vietato sempre:** ricreare/sovrascrivere `.hc` · formattare `D:` · cancellare file Toshiba · montare il volume **in questo mandato agent**.

---

## 1. Architettura

### 1.1 Cifratura A2

| Layer | Ruolo |
|-------|--------|
| File-container VeraCrypt | **Unica** cifratura a riposo del backup |
| `V:` montato | Solo workspace operativo Auth B |
| **age** | **Fuori scope** EXT-001 A2 |
| Copia `.hc` su secondo supporto | Unica via verso DR **meno** dipendente dal singolo Toshiba |

### 1.2 Tre oggetti (non confondere)

| Oggetto | Cos’è | Dove |
|---------|-------|------|
| **Volume cifrato** | `omnia-ext001.hc` | `D:\OMNIA-DR\` |
| **Archivio backup** | `omnia-commercial-*.archive.gz` (+ SHA/MANIFEST) | Dentro `V:` dopo Auth B |
| **Copia DR indipendente** | Secondo file `.hc` (o futuro A1) | Altro disco/offline — **oggi NON esiste** |

**SPO F:** finché c’è un solo `.hc` sul Toshiba, il recupero dipende da quel dispositivo + password VeraCrypt. **NON DIMOSTRATO** recupero indipendente.

---

## 2. Spazio e soglie

| Voce | Bound | Natura |
|------|-------|--------|
| dataSize DB | ≈ 10,92 MB | Misurato Founder |
| Archive gzip atteso | tipicamente ≤ ~15 MB | **STIMA** |
| Archive **min** accettabile post-dump | Length **> 0** e stabile | Gate L1 |
| Archive **max** allarme | se Length **> 100 MB** con dataSize ~11 MB → **STOP investigare** (non cancellare) | **STIMA** soglia |
| mongod locale dbpath vuoto | ≈ **201 MB** | **MISURATO** lab Linux 8.0.38 |
| Free su `V:` prima dump | ≥ **100 MB** | STOP se minore |
| Contenitore | 512 MB | Misurato |

**`mongod --dbpath` su `V:`: VIETATO.**  
**`V:` adeguato** per dump+SHA+MANIFEST (stime). Size reale dump: solo dopo Auth B.

```powershell
$free = (Get-Volume -DriveLetter V).SizeRemaining
if ($free -lt 100MB) { Write-Error "STOP: V: free < 100MB" }
```

---

## 3. Sicurezza Windows

| Area | Classe | Note |
|------|--------|------|
| TEMP/TMP dump su `V:\tmp` | **Mitigabile** | Obbligatorio in Auth B |
| Password via prompt (no argv) | **Mitigabile** | |
| No `railway link` / flag espliciti | **Mitigabile** | |
| `--tunnel-only` stampa secret | **Residuo** (consenso Auth A) | `cls`; non salvare |
| pagefile / hibernation / crash dump | **Residuo** | Non ibernare in sessione sensibile |
| Prefetch / Recent / Event Log | **Residuo** | Mount as removable aiuta poco |
| dbpath mongod su `%LOCALAPPDATA%` | **Residuo** | Solo motore vuoto; cleanup dopo L2b |
| VeraCrypt non cifra ciò che sta su `C:` | **Fatto** | Non dichiarare il contrario |
| Credenziali in chat/repo/screenshot | **STOP** | |
| `railway up` / deploy / restore commerciale | **STOP** | |
| dryRun senza `--host/--port` | **STOP** | |
| dbpath mongod su `V:` | **STOP** | |

---

## 4. Prep PC (nessuna auth commerciale)

### 4.1 Installer VeraCrypt — MSI (caso Founder) ed EXE

```powershell
Get-ChildItem -Path "$env:USERPROFILE\Downloads","$env:USERPROFILE\Desktop" `
  -Include "VeraCrypt*.msi","VeraCrypt*.exe" -Recurse -ErrorAction SilentlyContinue |
  Select-Object FullName,Length,LastWriteTime,Extension
```

```powershell
$VcSetup = "INCOLLA_FULLNAME_ESATTO"
Get-FileHash -Algorithm SHA256 $VcSetup   # = hash CALCOLATO localmente
Get-AuthenticodeSignature $VcSetup | Format-List Status,SignerCertificate,StatusMessage
```

| Passo | Significato |
|-------|-------------|
| Hash calcolato | Solo prova di integrità locale del file che hai |
| Hash **confrontato** | Solo se uguale a hash/PGP da [veracrypt.io](https://veracrypt.io) / IDRIX Digital Signatures |
| Authenticode Valid | Tipico su EXE; su **MSI** può mancare |

**Non** dichiarare “firma verificata” se manca il confronto con fonte ufficiale.  
Annotare: `hash_calculated=…` · `hash_matched_official=yes|no|not_checked` · `authenticode=…`.  
**Non** reinstallare VeraCrypt 1.26.31 già installato.

### 4.2 Tool (verifica presenza)

```powershell
veracrypt /version
railway version
mongodump --version
mongorestore --version
mongosh --version
# opzionale L2b:
mongod --version
Get-PSDrive D | Select-Object Name,Used,Free
Get-Item "D:\OMNIA-DR\omnia-ext001.hc" | Format-List FullName,Length
```

Atteso: tool presenti · `.hc` ~512 MB · `D:` presente.  
Per **Auth A** bastano: `railway`, `mongosh` (e account Railway).  
Per **Auth B** servono anche: `mongodump`, `mongorestore`, VeraCrypt mount, `.hc`.

---

## 5–6. Mount `V:` + TEMP — **solo prima di Auth B** (non richiesti per Auth A)

Auth A (preflight RO) **non** richiede montare il Toshiba. Il contenitore può restare smontato.

Quando (e solo quando) si prepara Auth B:

1. Mount **solo** `D:\OMNIA-DR\omnia-ext001.hc` → `V:` · removable medium.  
2. `Get-Volume V` → NTFS · free ≥ 100 MB.  
3. `New-Item V:\tmp, V:\omnia-dr`.  
4. Sessione PowerShell:

```powershell
Set-PSReadLineOption -HistorySaveStyle SaveNothing -ErrorAction SilentlyContinue
$env:TEMP = 'V:\tmp'; $env:TMP = 'V:\tmp'
if ($env:TEMP -notlike 'V:\*') { Write-Error 'STOP: TEMP non su V:' }
```

---

## 7. Identità Railway + quale Mongo (`MongoDB` vs `MongoDB-mkOx`) — **Auth A**

### 7.1 Divieti

`railway link` · `unlink` · `up` · `redeploy` · `down` · `deploy` · `--no-ssh` · mutate env/service

### 7.2 Project / env

```powershell
$RailProject = "INCOLLA_PROJECT_ID"   # UUID
$RailEnv     = "INCOLLA_ENV_NAME"
if ($RailProject -notmatch '^[0-9a-fA-F-]{36}$') { Write-Error 'STOP: Project ID' }
railway whoami
railway status --project $RailProject --environment $RailEnv
```

Ignora `railway status` senza flag. **Non** `link`.

### 7.3 Scelta del Mongo corretto (obbligatoria)

1. UI → servizio **`omnia-api`** → Variables → `MONGO_URL` come **Reference**  
   forma `${{NomeServizio.MONGO_URL}}` → annota **solo** `NomeServizio`  
   (es. `MongoDB` **oppure** `MongoDB-mkOx` — quello che appare nella reference; Auth A: **`MongoDB`**).  
2. **Non** aprire il secret URI · **non** screenshot.  
3. Sul servizio così nominato: annota solo `MONGOHOST` / private hostname.  
4. Bind:

```powershell
$RailMongo = "INCOLLA_NOME_DA_REFERENCE"  # deve coincidere con ${{…}}
if ($RailMongo -match '(?i)^omnia-api$|api$') { Write-Error 'STOP: non Mongo' }
if ($RailMongo -notmatch '(?i)mongo') { Write-Error 'STOP: nome non Mongo' }
```

| PASS | STOP |
|------|------|
| `$RailMongo` = exact reference name da `omnia-api` | Indovinato · reference non letta · mismatch |

---

## 8. Tunnel — **Auth A**

```powershell
# VIETATO: railway connect MongoDB --tunnel-only -P 27017
railway connect $RailMongo --project $RailProject --environment $RailEnv --tunnel-only -P 27017
```

Atteso: `127.0.0.1:27017`. Secret in console → non salvare · `cls` a fine.

---

## 9. mongosh RO — **Auth A**

```powershell
$MongoUser = "INCOLLA_MONGO_USERNAME"  # Variables di $RailMongo
mongosh --host 127.0.0.1 --port 27017 -u $MongoUser --authenticationDatabase admin
```

```javascript
db.version()
db.hello()
db.getSiblingDB("omnia").getCollectionNames().length
db.getSiblingDB("omnia").stats().dataSize
exit
```

| Atteso | STOP |
|--------|------|
| ~8.0.38 · standalone · **57** · dataSize ~1e7 | Qualsiasi mismatch |

**Fine Auth A:** Ctrl+C tunnel · nessuna scrittura · **nessun** dump. Toshiba può restare chiuso.

---

## 10. Dump Mode B — **solo Auth B**

Prerequisiti: Auth B firmata (`FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md`) · Auth A **PASS** (non rifare) · `V:` montato · TEMP su `V:` · tunnel su **`MongoDB`**.

**Credenziali:** **vietato** passare la password su argv (`--password …`). Usare prompt interattivo oppure env di sessione non echo-ata, poi rimuovere. (Residuo Auth A: password in argv — non ripetere.)

```powershell
$Stamp = Get-Date -Format "yyyyMMddTHHmmss"
$OutDir = "V:\omnia-dr\p0-$Stamp"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if ($OutDir -notlike 'V:\*') { Write-Error 'STOP OUTDIR' }
$free = (Get-Volume -DriveLetter V).SizeRemaining
if ($free -lt 100MB) { Write-Error "STOP spazio $free" }

$Archive = Join-Path $OutDir "omnia-commercial-$Stamp.archive.gz"
# Password: prompt (omettere --password) OPPURE env non loggata — mai argv
mongodump --host 127.0.0.1 --port 27017 -u $MongoUser --authenticationDatabase admin `
  --db omnia --gzip --archive="$Archive"
$code = $LASTEXITCODE
Set-Content (Join-Path $OutDir "mongodump.exit") $code
$len = (Get-Item $Archive -ErrorAction SilentlyContinue).Length
$code; $len
```

| Gate | Criterio |
|------|----------|
| L1 PASS | `$code -eq 0` · `$len -gt 0` · path sotto `V:` |
| STOP allarme size | `$len -gt 100MB` → **non cancellare** · investigare |
| Interruzione | Solo se dump **fallito/parziale**: `Remove-Item $Archive` · **mai** cancellare l’unica copia L1 PASS |

**Copertura:** `--db omnia` senza `--collection` / senza exclude → tutte le collection standard del DB (attese **57**).  
**Mode B standalone:** **non-PIT** cross-collection · scheduler **non** fermati · **non** L4 · **no `--oplog`**.

---

## 11. Verifica archivio

### 11.0

`mongorestore --dryRun` **non importa** documenti ma **si connette** a un server. Default = `localhost:27017`.  
**VIETATO** omettere `--host`/`--port`.

### 11.1 L2a SHA-256 offline (obbligatorio)

**Chiudere il tunnel prima.** SHA solo sul file in `V:\` · **nessuna** connessione DB.

```powershell
$hash = (Get-FileHash -Algorithm SHA256 $Archive).Hash
$hash | Set-Content "$Archive.sha256"
$len = (Get-Item $Archive).Length
```

### 11.2 L2b dryRun locale `:27018` (obbligatorio per Auth B)

dbpath **solo** su C: (`%LOCALAPPDATA%\omnia-ext001-dryrun-mongod`) · ≈201 MB · **mai** su `V:`.  
Archive **letto** da `V:` · **non** sovrascritto. Tunnel **già chiuso**.

```powershell
$LocalDb = Join-Path $env:LOCALAPPDATA "omnia-ext001-dryrun-mongod"
New-Item -ItemType Directory -Force -Path $LocalDb | Out-Null
# altra finestra: mongod --dbpath $LocalDb --port 27018 --bind_ip 127.0.0.1
mongorestore --host 127.0.0.1 --port 27018 --gzip --archive="$Archive" `
  --dryRun --nsInclude="omnia.*" -v
# cleanup: stop mongod; Remove-Item -Recurse -Force $LocalDb
```

Se `:27018` non avviabile → **STOP** Auth B (L1+SHA documentati).  
**Nessun** dryRun via tunnel/Mongo commerciale senza **nuova** autorizzazione.

### 11.3 L2b-alt tunnel — **fuori Auth B**

Richiede mandato Founder dedicato. **Non** incluso in Auth B.

### 11.4 L3

Dal log `-v` del dryRun **locale**: ns `omnia.*` coerenti con 57 — senza import documenti.

---

## 12. Residui

Dopo L1 PASS l’archive **resta** su `V:` (è il backup). Protezione a riposo = **dismount**.  
`Remove-Item` ≠ wipe forense. Non `shred` come garanzia.

---

## 13. MANIFEST + dismount + copia DR

```powershell
$ManifestPath = Join-Path $OutDir "MANIFEST.json"
$hash = (Get-FileHash -Algorithm SHA256 $Archive).Hash
[ordered]@{
  stamp=$Stamp; mode="B"; topology="standalone"
  mongo_version="INCOLLA"; collections_expected=57
  dataSize_approx="INCOLLA"; archive_bytes=(Get-Item $Archive).Length
  archive_sha256=$hash; media_file_count=0; media_skipped=$true
  consistency="non_PIT_standalone"; l4=$false
  destination="A2_veracrypt"; container="omnia-ext001.hc"; container_mb=512
  age_used=$false; encryption_at_rest="veracrypt_only"
  railway_mongo_service_matched_via_api_reference=$true
  dump_archive_size_budget_note="15MB_estimate_not_measured"
  veracrypt_installer_hash_matched_official="yes|no|not_checked"
  dryRun_target="local_27018|tunnel_27017_explicit|sha_only"
  independent_dr_copy_of_hc="no|yes_second_media"
} | ConvertTo-Json | Set-Content $ManifestPath -Encoding utf8
```

Dismount `V:` · Ctrl+C tunnel · `cls`.  
**Consigliato (non Auth C):** con volume **smontato**, copia `omnia-ext001.hc` su secondo supporto offline.

---

## 14. Checklist

### PC (prima di Auth A) — Toshiba può restare chiuso

| # | Passo | ☐ |
|---|-------|---|
| P1 | OS/ESU/VeraCrypt 1.26.31 | |
| P2 | Installer: hash calcolato; matched official yes/no/not_checked | |
| P3 | `railway` + `mongosh` OK | |
| P4 | `.hc` esiste ~512 MB (verifica path; **non** montare se solo Auth A) | |

### Auth A

| # | Passo | ☐ |
|---|-------|---|
| A1 | Testo Auth A firmato | |
| A2 | status --project/--environment | |
| A3 | `$RailMongo` = reference `omnia-api` MONGO_URL | |
| A4 | tunnel esplicito | |
| A5 | mongosh: 8.0.38 · standalone · 57 | |

### Auth B (dopo Auth A PASS)

| # | Passo | ☐ |
|---|-------|---|
| B0 | Mount V: + TEMP (§5–6) · tools mongodump | |
| B1 | Testo Auth B firmato | |
| B2 | mongodump L1 | |
| B3 | SHA + dryRun esplicito | |
| B4 | MANIFEST · dismount · (opz.) copia `.hc` | |

---

## 15. Modelli di autorizzazione (**non** concessi qui)

### Auth A — preflight RO

```
OMNIA — AUTORIZZAZIONE PREFLIGHT READ-ONLY EXT-001 A2 — runbook docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md v1.4 — checklist §14 P completata — consentito: railway whoami/status/connect --tunnel-only + mongosh RO su servizio Mongo = reference MONGO_URL di omnia-api — VIETATO: mongodump, mongorestore non-dryRun, mutate Railway, deploy, montare/formattare Toshiba obbligatoriamente
```

### Auth B — dump

Testo completo da firmare: `docs/ops/FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md` §9.  
Sintesi (non sostituisce §9):

```
OMNIA — AUTORIZZAZIONE ESPLICITA AUTH B — EXT-001 A2 — vedi testo completo FOUNDER-AUTH-REQUEST-EXT001-A2-AUTH-B.md §9 (SHA locale; dryRun solo 127.0.0.1:27018; tunnel chiuso prima; no fallback commerciale senza nuova auth)
```

### Auth C — restore drill (futura, isolata)

```
OMNIA — AUTORIZZAZIONE RESTORE DRILL EXT-001 / EXT-003 — ambiente locale o isolato esplicitamente nominato — VIETATO restore su Mongo commerciale Railway — runbook v1.4 riferimento
```

---

## 16. Matrice · DR · decisione documentale

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Win10 Home 22H2 + VC file-container | Vendor OS list + stato Founder | **PASS** |
| No format D: / no overwrite `.hc` | §0, §5 | **PASS doc** |
| mongod ~201 MB · non su V: | lab + §2/§11.2 | **PASS** |
| dryRun host/port espliciti | §11 | **PASS doc** |
| 57 collection via `--db omnia` | design Tools | **PASS design** |
| Mongo identity 2 servizi | §7.3 | **PASS doc** (prova in Auth A) |
| Auth A/B/C separate | §14–15 | **PASS** |
| non-PIT dichiarato | §10 | **PASS** (limite) |
| Installer authenticity | hash match official | **APERTO** finché Founder non confronta |
| Copia DR indipendente `.hc` | — | **NON DIMOSTRATO** |
| Auth A eseguita | report 2026-12-01 | **PASS** |
| Auth B eseguita | — | **NO** |
| L4 / restore commerciale | — | **FAIL / vietato** |

### Capacità DR oggi

| Capacità | Stato |
|----------|-------|
| Destinazione cifrata pronta | **Sì** (`.hc` vuoto di dump) |
| Copia materiale DB off-box | **No** (dump non eseguito) |
| PIT | **No** |
| Indipendenza dal Toshiba | **No** (manca seconda copia `.hc` / A1) |
| Restore drill | **No** (Auth C futura) |

### Decisione finale

**AUTH A PASS** (eseguita 2026-12-01 · tunnel chiuso · no dump).

**Auth B:** ancora **non concessa** — richiede firma Founder separata.  
**Auth C:** futura.  
Non procedere al dump senza Auth B.
