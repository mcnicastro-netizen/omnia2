# EXT-001 — Runbook A2 · Windows 10 Home + VeraCrypt (Toshiba)

**Versione:** **1.2** · 2026-12-01 Europe/Rome  
**Sostituisce:** v1.1 (stesso file; incongruenze age / checklist / rinvii corrette)  
**Esecutore:** Founder · **non** Cloud Agent  

| Questo documento è | Questo documento **non** è |
|--------------------|----------------------------|
| Procedura completa, comandi PowerShell inline, STOP | Autorizzazione al dump |
| Checklist §14 con evidenze | Permesso a `railway link` / `up` / deploy |
| Architettura cifratura **unica** e coerente | Certificazione L4 / PIT |

**STOP documentale:** nessun dump finché non esiste la firma §15.  
Preparare/montare il contenitore **≠** autorizzare Mongo.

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
| 7 | Railway: identità esplicita **prima** del tunnel |
| 8 | Tunnel (comando completo con project/env/service) |
| 9 | Preflight Mongo read-only |
| 10 | Dump Mode B — comandi completi (solo post-firma §15) |
| 11 | Verifica L1–L3 |
| 12 | Cancellazione plaintext / residui |
| 13 | MANIFEST + dismount |
| 14 | Checklist Founder |
| 15 | Frase autorizzazione dump |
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

| Voce | Bound conservativo |
|------|-------------------|
| Archive `mongodump --gzip` | ≤ ~15 MB (≫ dataSize compresso tipico; bound alto) |
| Copia temp / buffering tool | ≤ ~20 MB |
| File `.sha256`, `mongodump.exit`, MANIFEST | ≤ ~1 MB |
| Round-trip dryRun (stream, no secondo archive pieno) | ≈ 0 extra su disco se `--archive` dryRun |
| Margine operativo | ≥ **50 MB** |
| **Totale need stimato** | **≪ 100 MB** |
| Contenitore | **512 MB** usable interno ≈ 500 MB dopo FS |

**Verdetto spazio:** 512 MB **sufficienti** per lo stato misurato attuale, con margine ampio.  
**Non** ricreare il contenitore.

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

### 4.1 Firma installer VeraCrypt (ancora aperta)

```powershell
Get-AuthenticodeSignature ".\VeraCrypt Setup x64.exe" | Format-List Status,SignerCertificate
Get-FileHash -Algorithm SHA256 ".\VeraCrypt Setup x64.exe"
```

| Atteso | STOP consigliato pre-dump |
|--------|---------------------------|
| Status Valid · signer IDRIX | Status non Valid · o annotare `firma=NON_VERIFICATA` e accettare rischio a firma dump |

Alternativa PGP: [Digital Signatures](https://veracrypt.io/en/Digital%20Signatures.html).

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

## 7. Railway — identità esplicita **prima** del tunnel

### 7.1 Divieti assoluti

Non eseguire mai in questa procedura:

`railway link` · `railway unlink` · `railway up` · `railway redeploy` · `railway down` · `railway deploy` · `railway environment` (mutate) · `railway service` (mutate) · `--no-ssh`

### 7.2 Valori da UI (foglio Founder, non repo)

Dal browser Railway (account Founder):

- **Project ID** (UUID, Settings)  
- **Environment** (nome esatto UI)  
- **Service Mongo** (nome esatto del plugin DB — tipicamente `MongoDB`, **mai** `omnia-api`)

### 7.3 Variabili di sessione (obbligatorie)

```powershell
# Incolla SOLO valori letti dalla UI — non inventare
$RailProject = "INCOLLA_PROJECT_ID"
$RailEnv     = "INCOLLA_ENV_NAME"
$RailMongo   = "INCOLLA_NOME_SERVIZIO_MONGODB"   # es. MongoDB

if ($RailProject -notmatch '^[0-9a-fA-F-]{36}$') { Write-Error 'STOP: Project ID non sembra UUID' }
if ($RailMongo -match '(?i)api|omnia-api') { Write-Error 'STOP: servizio sembra API, non Mongo' }
```

### 7.4 Prove di identità (sola lettura)

```powershell
railway whoami
railway status --project $RailProject --environment $RailEnv
```

| Atteso | STOP |
|--------|------|
| Account Founder · progetto/env = commerciali attesi | Account/progetto/env errati |

```powershell
# Contesto implicito della cartella: IGNORARE se diverso
railway status
```

Se questo (senza flag) mostra altro progetto: **non** fare `link` · continua solo con `$RailProject` / `$RailEnv`.

**STOP** se non puoi dimostrare a voce alta: “sto per connettermi al servizio Mongo del progetto X env Y”.

---

## 8. Tunnel — comando **completo** (non è il dump)

**Terminale A** (resta aperto):

```powershell
# VIETATO: railway connect MongoDB --tunnel-only -P 27017
# (manca project/env → rischio contesto implicito)

railway connect $RailMongo `
  --project $RailProject `
  --environment $RailEnv `
  --tunnel-only `
  -P 27017
```

| Atteso | STOP |
|--------|------|
| Tunnel su `127.0.0.1:27017` · hold fino a Ctrl+C | Errore progetto · connette API · chiede `--no-ssh` |

Se la CLI stampa password/URI: **non** salvare · usa solo la porta `27017` · username da UI Variables del servizio **Mongo** · password solo ai prompt successivi · a fine `Ctrl+C` + `cls`.

**Interruzione tunnel:** Ctrl+C · non dump · dismount `V:` se chiudi sessione.

---

## 9. Preflight Mongo read-only (identity gate)

**Terminale B** · TEMP già su `V:\tmp` · tunnel su.

```powershell
$MongoUser = "INCOLLA_MONGO_USERNAME"   # da UI Variables servizio Mongo
mongosh --host 127.0.0.1 --port 27017 -u $MongoUser --authenticationDatabase admin
```

Password al prompt (niente `--password` in chiaro).

In `mongosh`:

```javascript
db.version()
db.hello()
db.getSiblingDB("omnia").getCollectionNames().length
db.getSiblingDB("omnia").stats().dataSize
exit
```

| Check | Atteso | STOP |
|-------|--------|------|
| version | ~8.0.38 | altra major inattesa |
| hello | no `setName` (standalone) | replica set inattesa |
| count | **57** | ≠ 57 |
| dataSize | ~1e7 byte | ordine GB senza spiegazione |

Fallimento → Ctrl+C tunnel · Dismount · **nessun** dump.

Annota solo: version, standalone, 57, dataSize circa, ora Europe/Rome.

---

## 10. Dump Mode B — comandi completi

> **Eseguire solo dopo firma §15.**  
> Senza firma: fermarsi qui.

### 10.0 Prerequisiti immediati

- `V:` montato NTFS · free ≥ 100 MB (§2, §5)  
- TEMP=`V:\tmp` (§6)  
- Tunnel attivo (§8)  
- Identity gate PASS (§9)  
- Firma §15 presente  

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

## 11. Verifica archivio (L2–L3)

```powershell
Get-FileHash -Algorithm SHA256 $Archive | Tee-Object -FilePath "$Archive.sha256"
mongorestore --gzip --archive="$Archive" --dryRun --nsInclude="omnia.*"
$dry = $LASTEXITCODE
$dry
```

| PASS L2 | STOP |
|---------|------|
| `$dry -eq 0` · `.sha256` esiste | dryRun fail → conserva archive su `V:` · investiga · non cancellare alla cieca |

L3: dal log dryRun, namespace `omnia.*` coerenti con 57 — senza stampare documenti.

**Interruzione dryRun:** non cancella l’archive · ripeti dryRun.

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

### 13.1 MANIFEST.json (su `V:\omnia-dr\p0-…\`)

Campi minimi (no secret): `stamp`, `mode:B`, `topology:standalone`, `mongo_version`, `collections_expected:57`, `dataSize_approx`, `archive_sha256`, `media_file_count:0`, `consistency:non_PIT_standalone`, `l4:false`, `destination:A2_veracrypt`, `container:omnia-ext001.hc`, `container_mb:512`, `age_used:false`, `encryption_at_rest:veracrypt_only`, `veracrypt_installer_signature:verified|not_verified`.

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

### Pre-dump (obbligatorie prima della firma §15)

| # | Passo | Evidenza / risultato atteso | ☐ |
|---|-------|-----------------------------|---|
| 1 | OS/ESU/VeraCrypt 1.26.31 | Come §0 | |
| 2 | Firma installer §4.1 | Valid **o** `NON_VERIFICATA` annotata | |
| 3 | Tool railway + mongodump/mongosh | Comandi §4.2 OK | |
| 4 | `.hc` 512 MB intatto | `Get-Item` Length OK · non ricreato | |
| 5 | Mount `V:` NTFS free≥100MB | `Get-Volume` | |
| 6 | TEMP=`V:\tmp` | echo §6 | |
| 7 | `$RailProject/$RailEnv/$RailMongo` + `status --project/--environment` | Progetto/env commerciali · Mongo≠API | |
| 8 | Tunnel con **tutti** i flag §8 | 127.0.0.1:27017 | |
| 9 | mongosh identity | 8.0.38 · standalone · 57 | |

### Post-firma (solo dopo §15)

| # | Passo | Atteso | ☐ |
|---|-------|--------|---|
| 10 | Firma §15 | Testo esatto | |
| 11 | mongodump §10 | L1 | |
| 12 | SHA+dryRun §11 | L2 | |
| 13 | MANIFEST §13 | Scritto | |
| 14 | Dismount + eject | `Test-Path V:\` False | |

---

## 15. Frase esatta autorizzazione dump

```
OMNIA — AUTORIZZAZIONE ESECUZIONE EXT-001 A2 WINDOWS VERACRYPT — runbook docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md v1.2 — checklist §14 pre-dump voci 1-9 completate — cifratura a riposo=solo VeraCrypt — Mode B non-PIT accettato
```

Senza questa frase: **nessun** §10.

---

## 16. Matrice · rischi · decisione

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Comandi dump completi inline | §10–13 | **PASS doc v1.2** |
| Railway project/env/service espliciti | §7–8 · comando vietato documentato | **PASS doc** |
| age coerente | §1 solo VeraCrypt | **PASS** (contraddizione rimossa) |
| 512 MB + temp | §2 budget + STOP 100MB | **PASS** bound attuale |
| Checklist / frase allineate | §14–15 | **PASS** |
| L4 | standalone | **FAIL / non obiettivo** |
| Dump eseguito | — | **NO** |

**Rischi residui:** echo tunnel CLI · leak OS su C: · non-PIT · USB yank · firma installer aperta · SPOF Toshiba.

### Decisione

**A2 PRONTA PER REVISIONE FOUNDER** (runbook v1.2 coerente).  

**A2 NON PRONTA all’esecuzione dump** finché checklist §14 voci 1–9 + frase §15.
