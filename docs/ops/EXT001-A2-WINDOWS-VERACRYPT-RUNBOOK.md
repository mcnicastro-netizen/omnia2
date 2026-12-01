# EXT-001 — Runbook A2 · Windows 10 Home + VeraCrypt (Toshiba)

**Versione:** **1.3.1** · 2026-12-01 Europe/Rome  
**Sostituisce:** v1.3 (footprint mongod locale misurato · installer MSI)  
**Esecutore:** Founder · **non** Cloud Agent  

| Questo documento è | Questo documento **non** è |
|--------------------|----------------------------|
| Procedura completa, comandi PowerShell inline, STOP | Autorizzazione al dump **né** al preflight |
| Due firme distinte: **Auth A** (preflight RO) e **Auth B** (dump) | Permesso a `railway link` / `up` / deploy |
| Architettura cifratura **unica** (solo VeraCrypt) | Certificazione L4 / PIT |

**STOP:** Auth A e Auth B sono **separate**. Nessuna è concessa da questo documento.  
Preparare/montare il contenitore **≠** Auth A **≠** Auth B.

---

## Indice

| § | Contenuto |
|---|-----------|
| 0 | Stato Founder già fatto (non rifare) |
| 1 | Architettura cifratura **unica** (solo VeraCrypt) |
| 2 | Spazio 512 MB — budget e STOP |
| 3 | Sicurezza Windows (dimostrato / mitigato / residuo) |
| 4 | Prep PC (tool, firma installer) |
| 5 | Mount VeraCrypt → `V:` |
| 6 | TEMP su `V:` |
| 7 | Railway: identità progetto/env + **quale** Mongo (due servizi) |
| 8 | Tunnel (solo dopo **Auth A**) |
| 9 | Preflight Mongo read-only (solo dopo **Auth A**) |
| 10 | Dump Mode B (solo dopo **Auth B**) |
| 11 | Verifica archivio — SHA offline + dryRun **senza target implicito** |
| 12 | Residui |
| 13 | MANIFEST + dismount |
| 14 | Checklist (PC / Auth A / Auth B) |
| 15 | Frasi **Auth A** e **Auth B** |
| 16 | Matrice + decisione |

**Nessun rinvio** al runbook BitLocker. Tutti i comandi sono qui.

---

## 0. Stato reale già preparato — NON rifare

| Voce | Valore |
|------|--------|
| OS | Win10 Home 22H2 · build 19045.6466 · ESU → 2027-10-12 |
| VeraCrypt | 1.26.31 · firma installer **non** ancora verificata (§4.1) |
| Toshiba | `D:` NTFS · ~3,63 TB liberi · **non** formattato |
| Contenitore | `D:\OMNIA-DR\omnia-ext001.hc` · **512 MB** · AES · SHA-512/PBKDF2 · interno **NTFS** |
| Mount | Test OK come `V:` · poi smontato |
| Mongo noto | `omnia` · standalone 8.0.38 · 57 coll. · ≈ 10,92 MB |
| Media | local · `/app/.media` 0 file |
| Dump | **mai** eseguito |

**Vietato:** ricreare/sovrascrivere `.hc` · formattare `D:` · cancellare altri file Toshiba · modificare il contenitore senza nuova auth dedicata.

---

## 1. Architettura cifratura — **UNA sola scelta**

### Scelta ufficiale EXT-001 A2 (questa procedura)

| Layer | Ruolo |
|-------|--------|
| **VeraCrypt** (`omnia-ext001.hc`) | **Unica** cifratura a riposo del backup |
| File su `V:` a volume montato | Plaintext operativo temporaneo |
| Volume **smontato** | Backup inaccessibile senza password VeraCrypt |
| **age** | **Fuori scope** di EXT-001 A2 in questa revisione |

**Perché niente age qui**

- Mettere chiave privata age **dentro** `V:` / `.hc` = stessa custodia del backup → falsa separazione.  
- Mettere age senza procedura di recupero offline verificata = rischio di backup irrecuperabile.  
- VeraCrypt già soddisfa A2 (disco Founder cifrato).  

**Se in futuro** si vorrà VeraCrypt + age: auth **separata**, chiave privata age su supporto **diverso** dal Toshiba del `.hc`, con prova di recover. **Non** in questo runbook.

**Vietato in questo runbook:** `V:\keys`, `age-keygen` sul volume di backup, istruzioni contraddittorie “chiave dentro / fuori”.

---

## 2. Capacità 512 MB — budget e STOP

`db.stats` ≈ 10,92 MB **non** è la size del dump da sola. Budget operativo su **spazio libero interno a `V:`**:

| Voce | Bound | Natura |
|------|-------|--------|
| `db.stats` data | ≈ 10,92 MB | **Misurato** Founder |
| Archive `mongodump --gzip` | ≤ ~15 MB | **STIMA** (non misurata) |
| Temp / buffering tool | ≤ ~20 MB | **STIMA** |
| `.sha256`, exit, MANIFEST | ≤ ~1 MB | **STIMA** |
| **mongod locale vuoto (WiredTiger)** | ≈ **201 MB** dbpath dopo init | **MISURATO in lab** (Linux, Mongo **8.0.38**, 2026-12-01) — ordine di grandezza; Windows può variare |
| Margine su `V:` | ≥ **100 MB** free (STOP) | operativo |
| Contenitore | 512 MB | **Misurato** |

**Conseguenza:** mettere `mongod --dbpath` **dentro** `V:` (512 MB) insieme a dump + margine è **sconsigliato / spesso inadeguato**. La stima precedente «≪ 10 MB» per il dry-run locale era **errata** e viene **ritirata**.

**Verdetto spazio `V:`:** adeguato per **dump + SHA + MANIFEST** (stime ≪ 100 MB).  
**Non** adeguato come host sicuro del dbpath mongod locale (~200 MB+) senza rischiare il free-space STOP.  
**Non** ricreare il contenitore. Size dump reale: solo dopo Auth B.

**STOP spazio (prima del dump):**

```powershell
$free = (Get-Volume -DriveLetter V).SizeRemaining
echo $free
if ($free -lt 100MB) { Write-Error "STOP: spazio libero V: < 100 MB" }
```

Atteso: `$free` ≥ 104857600 · STOP se minore.

---

## 3. Sicurezza Windows — dimostrato / mitigato / residuo

| Area | Controllo nel runbook | Classe |
|------|------------------------|--------|
| TEMP/TMP dump | Forzati a `V:\tmp` (§6) | **Mitigato** (dimostrabile con `echo $env:TEMP`) |
| PowerShell history | `SaveNothing` in sessione | **Mitigato** (sessione) |
| Argomenti processo | No password in argv; prompt | **Mitigato** (best practice Mongo docs) |
| `--tunnel-only` echo secret | Non salvare; `cls`; chiudi terminale | **Residuo** schermo/CLI |
| pagefile / hibernation | Non ibernare a `V:` montato | **Residuo** (non disabilitiamo pagefile globalmente) |
| Event Log / Recent / Prefetch | Mount as removable; no claim di wipe | **Residuo** |
| Crash dump | Non dimostrato assente | **Residuo** |
| Railway CLI cache | Nessun `link`; comandi con flag espliciti | **Mitigato** design |
| Cancellazione SSD | `Remove-Item` ≠ forense; controllo = dismount | **Residuo** dichiarato |

**Non** si dichiara “C: pulito al 100%”.

---

## 4. Preparazione PC (senza Railway Mongo)

### 4.1 Firma / integrità installer VeraCrypt (caso concreto: **MSI**)

Il Founder ha usato un installer **MSI** (non solo EXE). Cerca **entrambi**:

```powershell
Get-ChildItem -Path "$env:USERPROFILE\Downloads","$env:USERPROFILE\Desktop" `
  -Include "VeraCrypt*.msi","VeraCrypt*.exe" -Recurse -ErrorAction SilentlyContinue |
  Select-Object FullName,Length,LastWriteTime,Extension
```

```powershell
$VcSetup = "INCOLLA_FULLNAME_ESATTO"   # .msi oppure .exe
Get-Item $VcSetup | Format-List FullName,Length,Extension
Get-FileHash -Algorithm SHA256 $VcSetup
# Authenticode (spesso utile su .exe; su .msi può essere assente o diverso):
Get-AuthenticodeSignature $VcSetup | Format-List Status,SignerCertificate,StatusMessage
```

| Tipo file | Verifica preferita |
|-----------|-------------------|
| **`.msi`** | SHA256 confrontato con hash ufficiale Downloads VeraCrypt **1.26.31** · e/o firma PGP del pacchetto · Authenticode se presente |
| **`.exe`** | `Get-AuthenticodeSignature` Status=Valid (IDRIX) · + SHA256 |

| Atteso | Annotazione |
|--------|-------------|
| Hash allineato al sito **oppure** Authenticode Valid | altrimenti `firma=NON_VERIFICATA` in checklist |

PGP: [Digital Signatures](https://veracrypt.io/en/Digital%20Signatures.html).

### 4.2 Tool

Esegui uno per volta; STOP se manca lo strumento necessario al dump (`mongodump`).

```powershell
veracrypt /version
railway version
mongodump --version
mongorestore --version
mongosh --version
Get-PSDrive D | Select-Object Name,Used,Free
Get-Item "D:\OMNIA-DR\omnia-ext001.hc" | Format-List FullName,Length
```

Atteso: VeraCrypt 1.26.x · CLI railway · tools Mongo · `D:` presente · `.hc` Length ~512 MB.

---

## 5. Mount contenitore → `V:`

1. Collega Toshiba → aspetta `D:`.  
2. VeraCrypt → lettera **`V:`** → Select File → **solo** `D:\OMNIA-DR\omnia-ext001.hc`.  
3. Spunta **Mount as removable medium** se c’è.  
4. Mount + password (mai in chat).

```powershell
Get-Volume -DriveLetter V | Select-Object DriveLetter,FileSystem,SizeRemaining
New-Item -ItemType Directory -Force -Path V:\tmp, V:\omnia-dr | Out-Null
```

| Atteso | STOP |
|--------|------|
| NTFS · SizeRemaining ≥ 100 MB | Assente / non NTFS / free &lt; 100 MB |

**Interruzione:** se mount fallisce → non procedere · non Force · non ricreare `.hc`.

---

## 6. TEMP solo su `V:`

Nella PowerShell del lavoro:

```powershell
Set-PSReadLineOption -HistorySaveStyle SaveNothing -ErrorAction SilentlyContinue
$env:TEMP = 'V:\tmp'
$env:TMP  = 'V:\tmp'
'TEMP=' + $env:TEMP
'TMP='  + $env:TMP
if ($env:TEMP -notlike 'V:\*') { Write-Error 'STOP: TEMP non su V:' }
```

| Atteso | STOP |
|--------|------|
| Stampa `V:\tmp` | Qualsiasi path `C:\…` |

Vietato: `Start-Transcript` · sleep/hibernation · stacco USB.

---

## 7. Railway — identità progetto/env + **quale Mongo** (due servizi)

> §7–9 richiedono **Auth A** (§15). Senza Auth A: **STOP** — niente tunnel, niente mongosh commerciale.

### 7.1 Divieti assoluti

`railway link` · `unlink` · `up` · `redeploy` · `down` · `deploy` · mutate env/service · `--no-ssh`

### 7.2 Project + environment (UI → foglio, non repo)

- **Project ID** (UUID)  
- **Environment** (nome esatto UI)

```powershell
$RailProject = "INCOLLA_PROJECT_ID"
$RailEnv     = "INCOLLA_ENV_NAME"
if ($RailProject -notmatch '^[0-9a-fA-F-]{36}$') { Write-Error 'STOP: Project ID non UUID' }
railway whoami
railway status --project $RailProject --environment $RailEnv
```

| Atteso | STOP |
|--------|------|
| Account Founder · progetto/env commerciali | Qualsiasi mismatch |

Ignora `railway status` senza flag (contesto cartella). **Non** fare `link`.

### 7.3 Quale dei **due** Mongo — prova di corrispondenza (senza copiare secret)

Esistono due servizi Mongo nel progetto. **Non** basta che il nome contenga “Mongo” o non sia `omnia-api`.

**Passo A — Cosa usa `omnia-api` (solo riferimento variabile)**

1. Railway → servizio **`omnia-api`** (API, non DB) → **Variables**.  
2. Trova `MONGO_URL` (o `DATABASE_URL` se presente).  
3. Se è una **Reference** Railway, il testo è del tipo:  
   `${{NomeServizioMongo.MONGO_URL}}`  
4. Annota **solo** `NomeServizioMongo` → questa è `$RailMongoRequired`.  
5. **Non** aprire/copiare il valore segreto dell’URI. **Non** screenshot.

**Passo B — Host privato (solo hostname, niente password)**

1. Sul servizio Mongo candidato (quello il cui nome = `$RailMongoRequired`): Variables → annota **solo** `MONGOHOST` / `RAILWAY_PRIVATE_DOMAIN` (hostname, es. `*.railway.internal`).  
2. Opzionale controllo: su `omnia-api`, se la UI mostra un’anteprima host della reference, verifica che l’host coincida — **senza** copiare user/password/query.

**Passo C — Bind sessione**

```powershell
$RailMongoRequired = "INCOLLA_NOME_DA_REFERENCE_OMNIA_API"  # esatto da ${{…}}
$RailMongo         = $RailMongoRequired
if ($RailMongo -match '(?i)api|omnia-api') { Write-Error 'STOP: non è un servizio Mongo' }
if (-not $RailMongo) { Write-Error 'STOP: nome Mongo da reference assente' }
# STOP se non hai completato Passo A: non indovinare il nome
```

| PASS | STOP |
|------|------|
| `$RailMongo` = nome dentro `${{…MONGO_URL}}` di `omnia-api` | Nome indovinato · due Mongo e reference non letta · mismatch host |

**Non assumere** che un servizio chiamato semplicemente `MongoDB` sia quello giusto se la reference dice altrimenti (es. `MongoDB-xxxx`).

---

## 8. Tunnel — solo dopo **Auth A**

**Terminale A:**

```powershell
# VIETATO (contesto implicito):
# railway connect MongoDB --tunnel-only -P 27017

railway connect $RailMongo `
  --project $RailProject `
  --environment $RailEnv `
  --tunnel-only `
  -P 27017
```

| Atteso | STOP |
|--------|------|
| Tunnel `127.0.0.1:27017` | Progetto/env/service errati · API |

Secret stampati dalla CLI: non salvare · `cls` a fine · username da UI del **medesimo** `$RailMongo`.

---

## 9. Preflight Mongo read-only — solo dopo **Auth A**

**Terminale B** · TEMP=`V:\tmp` · tunnel su · `$RailMongo` già bindato (§7.3).

```powershell
$MongoUser = "INCOLLA_MONGO_USERNAME"  # Variables del servizio $RailMongo — non dell'API
mongosh --host 127.0.0.1 --port 27017 -u $MongoUser --authenticationDatabase admin
```

Password al prompt.

```javascript
db.version()
db.hello()
db.getSiblingDB("omnia").getCollectionNames().length
db.getSiblingDB("omnia").stats().dataSize
exit
```

| Check | Atteso | STOP |
|-------|--------|------|
| version | ~8.0.38 | mismatch |
| hello | standalone (no setName) | RS inattesa |
| count | **57** | ≠ 57 |
| dataSize | ~10–12e6 | ordine inatteso |

Annota solo metadati (no URI/password). Fallimento → Ctrl+C tunnel · Dismount · **nessun** dump.

**Auth A termina qui** se non c’è ancora Auth B: puoi chiudere tunnel e dismount senza dump.

---

## 10. Dump Mode B — solo dopo **Auth B** (§15)

> Senza **Auth B**: fermarsi. Auth A **non** autorizza questa sezione.

### 10.0 Prerequisiti immediati

- **Auth B** presente (§15)  
- **Auth A** già PASS (identità Mongo §7.3 + tunnel + mongosh)  
- `V:` montato · free ≥ 100 MB · TEMP=`V:\tmp`  
- Tunnel attivo su `$RailMongo` corretto  

### 10.1 Crea OUTDIR

```powershell
$Stamp = Get-Date -Format "yyyyMMddTHHmmss"
$OutDir = "V:\omnia-dr\p0-$Stamp"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if ($OutDir -notlike 'V:\*') { Write-Error 'STOP: OUTDIR non su V:' }
$OutDir
```

Atteso: path `V:\omnia-dr\p0-…` · STOP se `C:` o `D:\` host.

### 10.2 Spazio STOP

```powershell
$free = (Get-Volume -DriveLetter V).SizeRemaining
if ($free -lt 100MB) { Write-Error "STOP spazio V: $free" }
```

### 10.3 mongodump

```powershell
$Archive = Join-Path $OutDir "omnia-commercial-$Stamp.archive.gz"
mongodump `
  --host 127.0.0.1 `
  --port 27017 `
  --username $MongoUser `
  --authenticationDatabase admin `
  --db omnia `
  --gzip `
  --archive="$Archive"
$code = $LASTEXITCODE
Set-Content -Path (Join-Path $OutDir "mongodump.exit") -Value $code
$code
(Get-Item $Archive -ErrorAction SilentlyContinue).Length
```

| PASS L1 | STOP / interruzione |
|---------|---------------------|
| `$code -eq 0` · Length &gt; 0 · path sotto `V:` | exit ≠ 0 · Length 0/assente · file fuori `V:` → `Remove-Item` parziale se esiste · **non** dichiarare PASS · non dryRun su spazzatura |

**Ctrl+C a metà dump:** elimina `$Archive` se presente · non verificare · non smontare finché non hai chiuso processi · poi Dismount quando sicuro.

**Limite:** standalone → **no `--oplog`** → **non-PIT** · scheduler **non** fermati · **non** L4.

---

## 11. Verifica archivio (L2–L3) — **niente target implicito**

### 11.0 Fatto tecnico (verificato in lab locale agent, 2026-12-01)

- `mongorestore --dryRun` **non importa** documenti (summary: `0 document(s) restored`), ma **si collega comunque** a un server Mongo.  
- Default MongoDB Tools: **`localhost:27017`** se ometti `--host`/`--port`.  
- Con tunnel Railway su `27017`, un dryRun **senza** host/port punta al **commerciale** (o fallisce/inganna).  
- **VIETATO:**

```powershell
# VIETATO — target implicito
mongorestore --gzip --archive="$Archive" --dryRun --nsInclude="omnia.*"
```

### 11.1 L2a — offline (sempre, **senza** Mongo)

Preferibile **chiudere il tunnel** (`Ctrl+C` sul Terminale A) **prima** del dryRun, così `27017` non è il commerciale.

```powershell
Get-FileHash -Algorithm SHA256 $Archive | Tee-Object -FilePath "$Archive.sha256"
(Get-Item $Archive).Length
```

| PASS L2a | STOP |
|----------|------|
| Hash scritto · Length &gt; 0 | File assente |

### 11.2 L2b — dryRun su mongod locale `:27018` (opzionale)

**Misura lab (2026-12-01):** `mongod` 8.0.38 con dbpath vuoto occupa ≈ **201 MB** su disco subito dopo l’avvio (WiredTiger).  
Quindi:

- **VIETATO** usare `V:\tmp\…` come `--dbpath` sul contenitore da **512 MB** (conflitto con dump + STOP 100 MB free).  
- Se fai L2b: metti il dbpath throwaway su **`C:`** (solo motore vuoto; `--dryRun` non importa documenti). L’**archive resta su `V:`**.

```powershell
# Prerequisito: mongod installato. Tunnel commerciale: preferibile GIÀ CHIUSO.
$LocalDb = Join-Path $env:LOCALAPPDATA "omnia-ext001-dryrun-mongod"
New-Item -ItemType Directory -Force -Path $LocalDb | Out-Null
# Altra finestra PowerShell:
# mongod --dbpath "$env:LOCALAPPDATA\omnia-ext001-dryrun-mongod" --port 27018 --bind_ip 127.0.0.1

mongorestore `
  --host 127.0.0.1 `
  --port 27018 `
  --gzip `
  --archive="$Archive" `
  --dryRun `
  --nsInclude="omnia.*" `
  -v
$dry = $LASTEXITCODE
$dry
```

| PASS L2b | STOP |
|----------|------|
| exit 0 · `omnia.*` nel log · `0 document(s) restored` | host/port omessi · dbpath su `V:` · restore non-dry |

Cleanup: spegni mongod · `Remove-Item -Recurse -Force $LocalDb` (motore vuoto su C:, non il backup).

**Se `mongod` non è installato:** salta L2b · L2a (SHA) resta obbligatorio · per L3 ns usa §11.3 solo con Auth A.

### 11.3 L2b-alt — dryRun sul tunnel (Auth A; host/port espliciti)

Solo se serve elenco ns e non hai mongod locale. **Non** è offline.

```powershell
mongorestore `
  --host 127.0.0.1 `
  --port 27017 `
  --username $MongoUser `
  --authenticationDatabase admin `
  --gzip `
  --archive="$Archive" `
  --dryRun `
  --nsInclude="omnia.*" `
  -v
```

Password al prompt. Contatto RO commerciale; `--dryRun` non importa (lab: `0 document(s) restored`).

| PASS | STOP |
|------|------|
| exit 0 · `0 document(s) restored` | senza host/port · senza Auth A |

### 11.4 L3

Dal log `-v` dryRun: presenza delle collection attese (ordine di **57**) — **senza** stampare documenti.

---

## 12. Cancellazione plaintext / residui

**In questa architettura (solo VeraCrypt):** dopo L2 OK il file `.archive.gz` **resta su `V:`** (è il backup).  
A riposo la protezione è il **dismount**.

```powershell
# Opzionale: conferma che non esistono copie su C:
Get-ChildItem -Path $env:USERPROFILE\Downloads, $env:TEMP -Filter "*omnia-commercial*" -ErrorAction SilentlyContinue
```

Atteso: nessun dump su Download/Temp di C: (TEMP dovrebbe essere V:\tmp).

**Non** usare `shred` come garanzia.  
MANIFEST: `secure_delete=not_guaranteed; primary_control=veracrypt_dismount; age_used=false`.

---

## 13. MANIFEST + dismount

### 13.1 MANIFEST.json — comando completo (no secret)

Esegui **dopo** L2a (hash disponibile). Adatta i valori `INCOLLA_*` dai tuoi appunti preflight (solo metadati).

```powershell
$ManifestPath = Join-Path $OutDir "MANIFEST.json"
$sha = (Get-Content "$Archive.sha256" | Select-Object -First 1)
# Se Tee-Object ha scritto un oggetto, usa:
$hash = (Get-FileHash -Algorithm SHA256 $Archive).Hash
$manifest = [ordered]@{
  stamp = $Stamp
  mode = "B"
  topology = "standalone"
  mongo_version = "INCOLLA_VERSIONE"          # es. 8.0.38
  collections_expected = 57
  dataSize_approx = "INCOLLA_DATASIZE"        # numero da preflight
  archive_bytes = (Get-Item $Archive).Length
  archive_sha256 = $hash
  media_file_count = 0
  media_skipped = $true
  consistency = "non_PIT_standalone"
  l4 = $false
  destination = "A2_veracrypt"
  container = "omnia-ext001.hc"
  container_mb = 512
  age_used = $false
  encryption_at_rest = "veracrypt_only"
  railway_mongo_service_matched_via_api_reference = $true
  dump_archive_size_budget_note = "15MB_estimate_not_measured"
  veracrypt_installer_signature = "INCOLLA_verified_or_not_verified"
  dryRun_target = "INCOLLA_local_27018_or_tunnel_27017_explicit"
}
$manifest | ConvertTo-Json | Set-Content -Path $ManifestPath -Encoding utf8
Get-Content $ManifestPath
```

Atteso: file JSON su `V:\…` · **nessuna** password/URI.

### 13.2 Dismount

```powershell
cd C:\
```

VeraCrypt → seleziona `V:` → **Dismount** (non Force).

```powershell
Test-Path V:\
```
Atteso: `False`.

Terminale A: `Ctrl+C` · `cls` · chiudi.  
Opzionale: copia `D:\OMNIA-DR\omnia-ext001.hc` (smontato) su secondo supporto.  
Eject Toshiba.

**USB yank a montato:** rischio corruzione · STOP · niente Force di routine.

---

## 14. Checklist Founder

### A — Solo PC (nessun commerciale; nessuna auth)

| # | Passo | Evidenza | ☐ |
|---|-------|----------|---|
| A1 | OS/ESU/VeraCrypt | §0 | |
| A2 | Firma installer | §4.1 Valid o NON_VERIFICATA | |
| A3 | Tool | §4.2 | |
| A4 | `.hc` intatto | Length ~512 MB | |
| A5 | Mount `V:` + TEMP | NTFS · free≥100MB · TEMP=V:\tmp | |

### B — Solo dopo **Auth A** (§15)

| # | Passo | Evidenza | ☐ |
|---|-------|----------|---|
| B1 | Auth A firmata | Testo §15 A | |
| B2 | Project/env status | §7.2 | |
| B3 | Mongo match via reference `omnia-api` | §7.3 `$RailMongo` = nome in `${{…}}` | |
| B4 | Tunnel esplicito | §8 | |
| B5 | mongosh RO identity | 8.0.38 · standalone · 57 | |

### C — Solo dopo **Auth B** (§15)

| # | Passo | Evidenza | ☐ |
|---|-------|----------|---|
| C1 | Auth B firmata | Testo §15 B | |
| C2 | mongodump | L1 | |
| C3 | SHA + dryRun **esplicito** | §11 (no default host) | |
| C4 | MANIFEST | §13.1 | |
| C5 | Dismount | `Test-Path V:\` False | |

---

## 15. Due autorizzazioni distinte (frasi esatte)

### Auth A — preflight commerciale read-only (**non** dump)

```
OMNIA — AUTORIZZAZIONE PREFLIGHT READ-ONLY EXT-001 A2 — runbook docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md v1.3.1 — checklist §14 A completata — consentito: railway status/connect tunnel + mongosh RO su Mongo identificato via reference omnia-api — VIETATO: mongodump, restore non-dryRun, mutate Railway, deploy
```

### Auth B — dump Mode B (solo dopo Auth A PASS)

```
OMNIA — AUTORIZZAZIONE ESECUZIONE DUMP EXT-001 A2 WINDOWS VERACRYPT — runbook docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md v1.3.1 — Auth A PASS — checklist §14 B PASS — cifratura a riposo=solo VeraCrypt — Mode B non-PIT accettato — dryRun solo con host/port espliciti — mongod locale non su V:
```

**Regole**

- Auth A **non** implica Auth B.  
- Auth B **non** sostituisce Auth A (il preflight deve risultare PASS).  
- Questo file / questo commit **non** concedono né A né B.

---

## 16. Matrice · rischi · decisione

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| dryRun senza target implicito | §11 · lab locale dryRun | **PASS doc v1.3** |
| Identità Mongo tra due servizi | §7.3 reference `${{Servizio.MONGO_URL}}` | **PASS doc** (prova a carico Founder in Auth A) |
| Auth A ≠ Auth B | §14–15 | **PASS doc** |
| Budget dump su V: | §2 stime ≪100 MB vs 512 MB | **PASS** (stima) |
| mongod locale su V: | lab ≈201 MB | **NON OK** — vietato in §11.2 |
| Installer MSI | §4.1 Include .msi+.exe | **PASS doc** |
| MANIFEST | §13.1 | **PASS doc** |
| Dump / preflight / Auth A-B | — | **NO / non concesse** |
| L4 | standalone | **FAIL / non obiettivo** |

**Rischi residui:** echo tunnel · leak OS C: (anche dbpath throwaway L2b) · non-PIT · USB yank · firma MSI aperta · SPOF Toshiba · dryRun-on-tunnel = RO commerciale.

### Decisione

**A2 PRONTA PER REVISIONE FOUNDER** (v1.3.1 chiude le due riserve: footprint mongod + MSI).  

**NON PRONTA** per Auth B. **Auth A non concessa** qui.
