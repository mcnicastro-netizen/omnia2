# EXT-001 — Runbook A2 · Windows 10 Home + VeraCrypt (Toshiba)

**Versione:** 1.1 · 2026-12-01 Europe/Rome  
**Branch tip atteso:** `cursor/ciclo2-deep-tenant-isolation-b894`  
**Esecutore:** Founder sul PC Windows · **non** Cloud Agent  

| Cosa è questo documento | Cosa **non** è |
|-------------------------|----------------|
| Procedura completa di preparazione e (solo dopo nuova firma) dump Mode B | Autorizzazione a eseguire il dump |
| Checklist con STOP | Permesso a `railway link` / `railway up` / deploy |
| Controlli anti-progetto-sbagliato e anti-leak credenziali | Certificazione L4 / PIT |

**STOP finale di questo ciclo documentale:** nessun dump commerciale è autorizzato finché non esiste una firma Founder successiva e distinta.

---

## 0. Stato reale già preparato (Founder) — NON rifare

| Voce | Valore verificato |
|------|-------------------|
| OS | Windows 10 Home 22H2 · build **19045.6466** · ESU fino **2027-10-12** |
| `C:` | Non cifrato · BitLocker non disponibile |
| VeraCrypt | **1.26.31** installato · firma installer **non** ancora verificata (§2.1) |
| Toshiba | `D:` NTFS · ~3,63 TB liberi · **non** formattato |
| Cartella | `D:\OMNIA-DR` (nuova) |
| Contenitore | `D:\OMNIA-DR\omnia-ext001.hc` · **512 MB** · standard · AES · SHA-512/PBKDF2 |
| Volume interno | NTFS (prima FAT32, poi formattato **dentro** V: — **non** su D:) |
| Mount test | Montato come `V:` · poi **smontato** correttamente · `V:` assente |
| Mongo (già noto) | `omnia` · standalone **8.0.38** · **57** collection · ≈ **10,92 MB** |
| Media | `STORAGE_BACKEND=local` · `/app/.media` **0 file** |
| Dump | **Mai** eseguito |

**Regole assolute sul contenitore**

- **Non** ricreare `omnia-ext001.hc`.  
- **Non** sovrascrivere quel file nel wizard VeraCrypt.  
- **Non** formattare `D:`.  
- **Non** cancellare altri file del Toshiba.

---

## 1. Architettura (ricordo)

```
Mongo Railway (privato, servizio MongoDB)
    → tunnel SSH: railway connect … --tunnel-only --project … --environment …
    → 127.0.0.1:27017 sul PC
    → mongodump SOLO su V:\ (volume VeraCrypt montato)
    → SHA-256 + mongorestore --dryRun
    → (opzionale) age con chiave PRIVATA FUORI dal contenitore
    → elimina plaintext su V:
    → Dismount VeraCrypt → resta solo .hc cifrato su D:
```

**Cifratura A2 primaria = VeraCrypt** (a riposo, volume smontato).  
**age** = opzionale (§8): utile solo se la chiave privata sta **altrove** (USB/offline). Mettere la privata age **dentro** `omnia-ext001.hc` **annulla** la separazione delle protezioni → **non raccomandato**.

---

## 2. Preparazione PC (senza Railway, senza Mongo)

### 2.1 Verifica installer VeraCrypt (firma — alternativa)

Il Founder **non** ha trovato la scheda «Firme digitali». Possibili cause: file MSI, download incompleto, Explorer che nasconde la tab.

**Metodo A — PowerShell (EXE setup):**

1. Apri PowerShell.  
2. Vai alla cartella dove hai l’installer (es. Download).  
3. Esegui (adatta il nome file reale):

```powershell
Get-Item ".\VeraCrypt*.exe" | Format-List Name,Length,LastWriteTime
Get-AuthenticodeSignature ".\VeraCrypt Setup x64.exe" | Format-List *
```

| Risultato atteso | STOP se |
|------------------|---------|
| `Status = Valid` · firmatario tipo **IDRIX** / VeraCrypt Foundation | Status ≠ Valid · firmatario sconosciuto · file assente |

**Metodo B — checksum SHA** (se sul sito Downloads c’è l’hash ufficiale della stessa versione **1.26.31**):

```powershell
Get-FileHash -Algorithm SHA256 ".\VeraCrypt Setup x64.exe"
```

Confronta a occhio con l’hash pubblicato su [veracrypt.io](https://veracrypt.io) Downloads · **non** condividere screenshot inutili.

**Metodo C — firma PGP** (più lungo): scarica `.sig` + chiave pubblica vendor · fingerprint atteso documentato su [Digital Signatures](https://veracrypt.io/en/Digital%20Signatures.html) · Gpg4win.  
Se nessuno dei metodi è fattibile **ora**: annotare in checklist `firma_installer=NON_VERIFICATA` · **non** è blocco al solo ripasso del runbook, ma è **STOP consigliato** prima del dump commerciale.

### 2.2 Tool richiesti (verifica sola)

Apri **PowerShell** e lancia **un comando per volta**:

```powershell
veracrypt /version
```
Atteso: indica 1.26.x · STOP se comando non trovato.

```powershell
railway version
```
Atteso: stampa versione CLI · STOP se assente.

```powershell
mongodump --version
mongorestore --version
mongosh --version
```
Atteso: MongoDB Database Tools / mongosh presenti · STOP se manca `mongodump`.

```powershell
age --version
```
Atteso: versione age **oppure** messaggio non trovato.  
Se manca age: **OK per A2** (VeraCrypt basta); age resta opzionale (§8).

```powershell
Get-PSDrive D | Select-Object Name,Used,Free
```
Atteso: `D:` presente · Free grande (TB) · STOP se `D:` assente (Toshiba scollegato).

```powershell
Get-Item "D:\OMNIA-DR\omnia-ext001.hc" | Format-List FullName,Length,LastWriteTime
```
Atteso: file esiste · Length ≈ **512 MB** (circa 536870912 byte ± header/FS) · STOP se assente o Length assurda (es. pochi KB) · **non** ricrearlo.

---

## 3. Apertura e montaggio del contenitore

Esegui **solo** quando sei pronto a lavorare (poi smonta a fine sessione).

1. Collega il Toshiba · aspetta che appaia `D:`.  
2. Apri **VeraCrypt**.  
3. Seleziona una lettera libera, preferibilmente **`V:`**.  
4. **Select File…** → scegli **esattamente**  
   `D:\OMNIA-DR\omnia-ext001.hc`  
   (**non** «Create Volume», **non** un altro file).  
5. Spunta se disponibile: **Mount volume as removable medium**.  
6. **Mount** → digita la password (mai in chat / mai in file).  
7. Opzioni consigliate: non salvare password nella sessione Windows.

**Verifica mount**

```powershell
Get-PSDrive V | Format-List
Get-Volume -DriveLetter V | Select-Object DriveLetter,FileSystem,FileSystemLabel,Size,SizeRemaining
```

| Atteso | STOP se |
|--------|---------|
| `V:` esiste · FileSystem **NTFS** · SizeRemaining ≫ 100 MB | `V:` assente · FileSystem ≠ NTFS · spazio interno &lt; 200 MB |

Crea cartelle di lavoro (**solo** su `V:`):

```powershell
New-Item -ItemType Directory -Force -Path V:\tmp, V:\omnia-dr | Out-Null
```

Atteso: nessun errore · cartelle create.

---

## 4. Verifica destinazione anti-leak su `C:`

Nella **stessa** finestra PowerShell che userai per dump/verifiche:

```powershell
Set-PSReadLineOption -HistorySaveStyle SaveNothing -ErrorAction SilentlyContinue
$env:TEMP = 'V:\tmp'
$env:TMP  = 'V:\tmp'
echo $env:TEMP
echo $env:TMP
```

| Atteso | STOP se |
|--------|---------|
| Entrambi stampano `V:\tmp` | Puntano a `C:\Users\…\AppData\Local\Temp` |

**Non** avviare `Start-Transcript`.  
**Non** ibernare/sospendere il PC a `V:` montato.  
**Non** staccare il USB finché non hai fatto Dismount.

---

## 5. Preflight Railway — identità esplicita (SENZA link, SENZA up)

### 5.1 Perché questo blocco è critico

In passato: `railway link` accidentale sul commerciale + `railway up` = incidente.  
Quindi:

- **Vietato** in questa procedura: `railway link`, `railway unlink`, `railway up`, `railway redeploy`, `railway down`, `railway environment`, `railway service`, deploy, restart.  
- **Obbligatorio:** ogni comando `connect` con **`--project`** e **`--environment`** espliciti.  
- Il servizio da connettere è **solo** quello **MongoDB** (plugin DB), **mai** `omnia-api` / API.

### 5.2 Annota ID progetto (dal browser, non dalla chat)

1. Apri dashboard Railway nel browser (account Founder).  
2. Apri il progetto commerciale atteso (nome tipico `omnia-api`).  
3. **Settings → General** (o equivalente) → copia **Project ID** (UUID).  
4. Annota su foglio o Password Manager:  
   - Project ID = `…`  
   - Environment name = esatto come in UI (spesso `production` o `produzione` — **usa quello vero**)  
   - Service Mongo name = esatto (spesso `MongoDB`)  

**Non** incollare Project ID / token in questo repository.

### 5.3 Controlla cosa “vede” la CLI (sola lettura)

```powershell
railway whoami
```
Atteso: il **tuo** account Founder · STOP se account sbagliato / non loggato → `railway login` (solo login, non link).

```powershell
railway list
```
Atteso: elenco progetti · individua a occhio il commerciale · STOP se non lo vedi.

Verifica esplicita **senza** usare il link della cartella corrente:

```powershell
# Sostituisci i placeholder con i valori annotati al §5.2 — NON usare valori di esempio inventati
railway status --project "INCOLLA_PROJECT_ID" --environment "INCOLLA_ENV_NAME"
```

| Atteso | STOP se |
|--------|---------|
| Nome progetto = commerciale atteso · env corretto | Progetto staging/altro · env sbagliato · errore auth |

Se `railway status` senza `--project` mostra un progetto diverso: **ignoralo** — non fare `railway link` per “sistemarlo”. Usa sempre i flag espliciti.

### 5.4 Preflight tunnel (apre tunnel — **non** è ancora il dump)

Apri un **Terminale A** dedicato. Lascia aperto fino a fine lavoro.

```powershell
railway connect "INCOLLA_NOME_SERVIZIO_MONGODB" `
  --project "INCOLLA_PROJECT_ID" `
  --environment "INCOLLA_ENV_NAME" `
  --tunnel-only `
  -P 27017
```

| Atteso | STOP se |
|--------|---------|
| Tunnel attivo · ascolto su `127.0.0.1:27017` · messaggio di hold fino a Ctrl+C | Chiede servizio API · errore progetto · usa TCP pubblico perché hai messo `--no-ssh` (non farlo) |

**Credenziali stampate dalla CLI:** `--tunnel-only` **può stampare** user/password/URL.  
Trattale come **compromissione di schermo**:

- Non salvare quella riga in file / screenshot / chat.  
- Annota **solo** che la porta locale è `27017`.  
- Username: leggilo dalla UI Variables del servizio **Mongo** (`MONGOUSER` o equivalente) — non dal log se puoi evitarlo.  
- Password: **non** copiarla da quella stampa in un file; la digiterai al prompt di `mongosh`/`mongodump`.  
- A fine sessione: `Ctrl+C` sul tunnel · `cls` · chiudi la finestra.

**Vietato:** `--no-ssh` · usare `MONGO_PUBLIC_URL` · abilitare TCP Proxy pubblico “per comodità”.

---

## 6. Preflight Mongo **read-only** (identity gate)

Apri **Terminale B** (PowerShell) con TEMP già su `V:\tmp` (§4).  
Il tunnel (§5.4) deve essere ancora su.

Username: digita tu il valore (esempio sotto usa solo il **posto** del nome — sostituisci).

```powershell
mongosh --host 127.0.0.1 --port 27017 -u "INCOLLA_MONGO_USERNAME" --authenticationDatabase admin
```

Quando chiede `Enter password:` digita la password (**non** appare a video in modo utile) · Invio.

Nella shell `mongosh`, **un comando per volta**:

```javascript
db.version()
```
Atteso: stringa tipo `8.0.38` · STOP se major diversa o ambiente sospetto.

```javascript
db.hello()
```
Atteso: **nessun** `setName` di replica set (standalone) · STOP se risulta replica set e volevi Mode B-only senza ripiano.

```javascript
db.getSiblingDB("omnia").getCollectionNames().length
```
Atteso: **57** · STOP se ≠ 57.

```javascript
db.getSiblingDB("omnia").stats().dataSize
```
Atteso: ordine ≈ 10–12e6 byte (indicativo) · STOP se size enormemente diversa (GB) senza spiegazione.

Esci:

```javascript
exit
```

Registra su foglio / MANIFEST **solo**: version, standalone sì/no, n=57, dataSize circa, data/ora Europe/Rome.  
**Niente** URI, password, elenco documenti.

Se **qualsiasi** check fallisce → **STOP** · `Ctrl+C` tunnel · Dismount VeraCrypt · **nessun** dump.

---

## 7. Dump (SOLO dopo nuova firma Founder)

> Questa sezione è **proibita** finché non esiste una autorizzazione esplicita successiva del tipo indicato in §12.  
> Preparazione del contenitore VeraCrypt **≠** autorizzazione Mongo.

### 7.1 OUTDIR

```powershell
$Stamp = Get-Date -Format "yyyyMMddTHHmmss"
$OutDir = "V:\omnia-dr\p0-$Stamp"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
echo $OutDir
```
Atteso: path sotto `V:\omnia-dr\…` · STOP se path inizia con `C:` o `D:\` fuori dal volume montato.

### 7.2 mongodump — password in prompt (non in riga di comando)

```powershell
$Archive = Join-Path $OutDir "omnia-commercial-$Stamp.archive.gz"
mongodump `
  --host 127.0.0.1 `
  --port 27017 `
  --username "INCOLLA_MONGO_USERNAME" `
  --authenticationDatabase admin `
  --db omnia `
  --gzip `
  --archive="$Archive"
```

- **Non** aggiungere `--password` con valore in chiaro.  
- Se chiede password: digitarla al prompt.  
- **Non** usare `--uri` con password (visibile in Process Explorer / history).

```powershell
echo $LASTEXITCODE
(Get-Item $Archive).Length
```

| PASS L1 | STOP |
|---------|------|
| exit code **0** · Length **&gt; 0** · file su `V:` | exit ≠ 0 · Length 0 · file finito su `C:` → elimina e abort |

Scrivi exit code:

```powershell
Set-Content -Path (Join-Path $OutDir "mongodump.exit") -Value $LASTEXITCODE
```

**Limite consistenza (obbligatorio in MANIFEST):** Mongo **standalone** → **nessun** `--oplog` → **non** è un point-in-time cross-collection. Scheduler restano attivi (niente freeze). Questo è PASS-P0 (L1–L3), **non** L4.

---

## 8. Verifica archivio + cifratura aggiuntiva

### 8.1 SHA-256 e dry-run

```powershell
Get-FileHash -Algorithm SHA256 $Archive | Tee-Object -FilePath "$Archive.sha256"
mongorestore --gzip --archive="$Archive" --dryRun --nsInclude="omnia.*"
echo $LASTEXITCODE
```

| PASS L2 | STOP |
|---------|------|
| dryRun exit **0** · file `.sha256` creato | dryRun fallisce |

Per L3: dal log dryRun / strumenti, conferma namespace `omnia.*` coerenti con **57** collection — senza stampare contenuti.

### 8.2 age — quando sì / quando no

| Scelta | Quando |
|--------|--------|
| **Senza age (raccomandata per A2 puro)** | Protezione = VeraCrypt a riposo. Dopo verify: tieni `.archive.gz` **dentro** `V:` finché non smonti, **oppure** rinomina/conserva e smonta subito. |
| **Con age** | Solo se hai una **chiave privata age offline** (altro USB / cassaforte), **non** dentro `omnia-ext001.hc`. Cifri con la **public** key; privata mai nel contenitore del backup. |

Se age (chiave privata **fuori** dal contenitore):

```powershell
$Recipient = "age1...."   # solo public key
age -r $Recipient -o "$Archive.age" $Archive
Get-FileHash -Algorithm SHA256 "$Archive.age" | Tee-Object -FilePath "$Archive.age.sha256"
```

Poi elimina plaintext (§9).

Se **non** usi age: dopo verify puoi comunque smontare; il `.archive.gz` resta cifrato dal contenitore finché `V:` è smontato — ma **montando** `V:` il plaintext è leggibile: proteggi la password VeraCrypt.

---

## 9. Cancellazione plaintext e residui (limiti onesti)

### 9.1 Se hai prodotto `.age` verificato

```powershell
Remove-Item -Force $Archive
```

Atteso: resta `.age`, `.sha256`, `mongodump.exit`, MANIFEST.

### 9.2 Se **non** usi age

Il plaintext `.archive.gz` resta su `V:`. È accettabile **solo** perché a riposo (smontato) è dentro VeraCrypt.  
**Non** copiarlo su `C:` o su `D:\` fuori dal `.hc`.

### 9.3 Limiti cancellazione Windows/NTFS/SSD

- `Remove-Item` **non** è cancellazione forense.  
- `shred` **non** è garanzia su SSD/USB.  
- Controllo primario = **volume cifrato smontato** + non lasciare copie su `C:`.  
- Residui possibili: pagefile, hibernation, crash dump, Prefetch, shellbags, history (mitigati da §4, non eliminati al 100%).

Questo limite va scritto nel MANIFEST: `secure_delete=not_guaranteed_ssd; primary_control=veracrypt_dismount`.

---

## 10. MANIFEST (senza segreti)

Crea `V:\omnia-dr\p0-…\MANIFEST.json` a mano o con editor, campi minimi:

- `stamp`, `mode: B`, `topology: standalone`, `mongo_version`, `collections_expected: 57`  
- `dataSize_approx`, `archive_sha256` / `age_sha256`  
- `media_file_count: 0`, `media_skipped: true`  
- `consistency: non_PIT_standalone`, `l4: false`  
- `destination: A2_veracrypt`, `container: omnia-ext001.hc`, `container_mb: 512`  
- `age_used: true|false`, `age_key_location: offline|none`  
- `railway_project_id_checked: true` (senza scrivere l’ID se non vuoi)  
- `veracrypt_installer_signature: verified|not_verified`  
- **no** password, URI, username se evitabile  

---

## 11. Smontaggio e conservazione

1. Chiudi `mongosh` / PowerShell che usano `V:` (o `cd C:\`).  
2. VeraCrypt → seleziona `V:` → **Dismount** (non Force).  
3. Verifica:

```powershell
Test-Path V:\
```
Atteso: `False`.

4. Terminale tunnel: `Ctrl+C` · `cls` · chiudi.  
5. Opzionale backup a riposo: **copia** `D:\OMNIA-DR\omnia-ext001.hc` su secondo supporto offline (volume **smontato**).  
6. “Eject” Toshiba da Windows.

**Disconnessione USB a `V:` montato:** rischio corruzione → STOP · non Force routinario · al rimontaggio verifica file; se dump incompleto, ripeti dopo nuova auth.

---

## 12. Checklist manuale Founder (risultato atteso per riga)

| # | Passo | Risultato atteso | Barrare |
|---|-------|------------------|---------|
| 1 | OS/ESU/VeraCrypt 1.26.31 | Come §0 | ☐ |
| 2 | Firma installer (§2.1) | Valid **o** annotato NON_VERIFICATA | ☐ |
| 3 | Tool railway/mongodump/mongosh | Comandi OK | ☐ |
| 4 | `D:\OMNIA-DR\omnia-ext001.hc` ~512 MB | Esiste · non ricreato | ☐ |
| 5 | Mount `V:` NTFS | `Get-Volume` NTFS | ☐ |
| 6 | TEMP=`V:\tmp` | echo mostra V:\tmp | ☐ |
| 7 | `railway whoami` + `status --project/--environment` | Progetto/env commerciali | ☐ |
| 8 | `connect MongoDB … --tunnel-only` | Tunnel 127.0.0.1:27017 · **non** API | ☐ |
| 9 | mongosh identity | 8.0.38 · standalone · 57 | ☐ |
| 10 | **Nuova firma dump** (§13) | Testo esatto presente | ☐ **prima del dump** |
| 11 | mongodump su `V:` | L1 exit 0 size&gt;0 | ☐ solo post-firma |
| 12 | SHA + dryRun | L2 OK | ☐ |
| 13 | age o skip documentato | Chiave age non nel `.hc` se usata | ☐ |
| 14 | Plaintext gestito | No copie su C: | ☐ |
| 15 | Dismount + eject | `Test-Path V:\` = False | ☐ |

---

## 13. Gate autorizzazione dump (frase esatta)

Nessun dump finché il Founder non scrive (in chat/issue) sostanzialmente:

`OMNIA — AUTORIZZAZIONE ESECUZIONE EXT-001 A2 WINDOWS VERACRYPT — runbook docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md v1.1 — checklist §12 righe 1–9 completate — Mode B non-PIT accettato`

La preparazione del contenitore e di questo runbook **non** costituiscono tale autorizzazione.

---

## 14. PASS / STOP riepilogo

| Livello | Significato | Ottenibile qui |
|---------|-------------|----------------|
| L1 | dump exit 0 + size&gt;0 | Sì post-auth |
| L2 | SHA + dryRun | Sì post-auth |
| L3 | 57 collection | Sì se dump completo |
| L4 | PIT + ripristino dimostrato | **No** (standalone, no freeze, no EXT-003) |

---

## 15. Matrice requisito / verifica / evidenza / verdetto (prep)

| Requisito | Verifica | Evidenza | Verdetto |
|-----------|----------|----------|----------|
| Contenitore pronto | Path/size/NTFS | Founder §0 | **PASS prep** |
| No format D: | Procedura | Founder | **PASS** |
| Anti railway link/up | Divieti + `--project/--environment` | CLI help verificato in prep agent | **PASS design** |
| Credenziali non in argv | mongodump senza `--password` valore | MongoDB docs | **PASS design** |
| Tunnel stampa secret | Mitigazione cls / no save | docs railway connect | **RESIDUO** |
| age key separation | age opzionale · privata offline | Analisi §8 | **PASS design** |
| 512 MB sufficienti | vs ~11 MB DB | Bound | **PASS** |
| Firma VeraCrypt | §2.1 | Founder non verificata | **APERTO** |
| L4 | — | standalone | **FAIL / non obiettivo** |
| Dump eseguito | — | — | **NO** |

---

## 16. Rischi residui

- Leak OS su `C:` (pagefile, hibernation, Recent, shellbags)  
- Password in chiaro brevemente in RAM; crash dump  
- `--tunnel-only` può echo-are secret in console  
- USB yank a volume montato  
- Mode B non-PIT con scheduler attivi  
- SPOF Toshiba finché manca A1 / seconda copia `.hc`  
- Installer VeraCrypt firma non verificata  

---

## 17. Decisione

**A2 PRONTA PER NUOVA REVISIONE FOUNDER** (preparazione + runbook).  

**NON PRONTA ALL’ESECUZIONE DUMP** finché: checklist §12 (1–9) + firma §13 (+ consigliata verifica firma installer).
