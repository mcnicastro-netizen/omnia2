# EXT-001 — Runbook A2 Windows (BitLocker) · Mode B

> **STORICO / NON PRIMARIO sul PC Founder attuale (2026-12-01).**  
> Win10 Home + Toshiba `D:` → path operativo sostitutivo:  
> **`docs/ops/EXT001-A2-WINDOWS-VERACRYPT-RUNBOOK.md` v1.4 FINAL** (file-container VeraCrypt, senza formattare `D:`).  
> Questo file resta come riferimento se in futuro esiste un volume BitLocker nativo.

**Stato:** sostituito per il Founder PC corrente · Auth A/B/C **non** concesse · dump **NON autorizzato**  
**Esecutore:** Founder su PC Windows · **non** Cloud Agent  
**Destinazione (originale):** volume BitLocker (A2)  
**Metodo rete:** Railway CLI **SSH tunnel** (`railway connect … --tunnel-only`) → `mongodump` su `127.0.0.1`  
**Divieti:** Mongo pubblico · TCP proxy pubblico come via primaria · dump su disco non cifrato · Cursor VM  

Auth precedente EXT-001 / STOP-PREFLIGHT **non** autorizza l’esecuzione. Per VeraCrypt: nuova checklist + nuova firma sul runbook sostitutivo.

---

## 0. Soluzione scelta (una sola)

| Voce | Scelta |
|------|--------|
| Dove gira `mongodump` | **PC Windows Founder** |
| Come si raggiunge Mongo | **Tunnel SSH Railway CLI** verso il servizio Mongo del progetto `omnia-api` / env `produzione` — host dump = `127.0.0.1` |
| Dove finisce il plaintext | **Solo** cartella su volume BitLocker (`OUTDIR`) |
| Cifratura file | **age** (ciphertext `.age` sullo stesso volume) |
| Media `/app/.media` | **Saltata** (0 file misurati) — MANIFEST `media_file_count=0` |
| Perché non altro | `mongodb.railway.internal` irraggiungibile da Windows; pubblicare Mongo **vietato**; dump su Railway lascia plaintext off-A2; Cursor VM non cifrata |

Fonte tunnel: [Railway CLI `railway connect`](https://docs.railway.com/cli/connect) — `--tunnel-only` implica `--ssh`, non richiede TCP Proxy pubblico.

**Rischio noto del tunnel:** `--tunnel-only` può **stampare** user/password/URL in console. Mitigazione obbligatoria §3.2 (non usare quella riga come “copia-incolla permanente”; preferire password via SecureString; clear screen; non loggare).

---

## 1. Architettura trasferimento

```
[Mongo Railway privato]
        │  SSH tunnel (Railway CLI, autenticato)
        ▼
[127.0.0.1:PORT sul PC Founder]
        │  mongodump --db=omnia --gzip --archive=OUTDIR\...
        ▼
[OUTDIR su volume BitLocker]  ← plaintext temporaneo
        │  sha256 · mongorestore --dryRun
        │  age -r <RECIPIENT> → .age
        ▼
[stesso OUTDIR]  ← resta .age + .sha256 + MANIFEST (no URI)
        │
        ▼
[delete plaintext .archive.gz]
```

Nessun hop su disco non cifrato. Nessun upload R2 in questo runbook.

---

## 2. Prerequisiti — controlli Founder (non invasivi)

Eseguire **prima** di chiedere la nuova autorizzazione. **Non** condividere output che contengano path utente con email, chiavi, URI.

### 2.1 BitLocker sulla lettera di destinazione

In PowerShell **Amministratore** (sostituire `X:` con la lettera scelta, es. `C:` o disco dedicato):

```powershell
manage-bde -status X:
```

| Campo da leggere | Criterio PASS | STOP se |
|------------------|---------------|---------|
| Conversion Status | Fully Encrypted (o equivalente “completamente crittografato”) | Non cifrato / in corso / sospeso |
| Protection Status | Protection On | Protection Off |

**Non** dichiarare A2 OK senza queste due evidenze.  
**Non** condividere recovery key / password BitLocker.

### 2.2 Spazio libero

```powershell
Get-PSDrive X | Select-Object Used,Free
```

**PASS** se libero ≥ **200 MB** (bound conservativo vs ~11 MB DB + age + margine).  
**STOP** se inferiore.

### 2.3 Tool

```powershell
railway version
mongodump --version
mongorestore --version
age --version
```

| Tool | Minimo |
|------|--------|
| Railway CLI | installato; `railway whoami` = account Founder |
| mongodump / mongorestore | MongoDB Database Tools; compatibili con server **8.0** (tools recenti 100.x OK) |
| age | FiloSottile `age` (o `age-keygen` disponibile) |

Installazione tipica (Founder, fuori da questo agent): winget/scoop/choco o MSI Database Tools + binary age da release ufficiali — **non** eseguita da Cursor.

### 2.4 Chiave age

Una tantum (se non esiste):

```powershell
age-keygen -o $env:USERPROFILE\.config\age\omnia-dr.txt
# Annotare la riga "public key" (age1...) su foglio offline
# File privato: solo sul volume cifrato; mai repo / chat / cloud sync non cifrato
```

### 2.5 Link Railway al progetto giusto

```powershell
railway login
railway link
# Selezionare: progetto omnia-api · environment produzione · (servizio qualsiasi per link)
railway status
```

Annotare solo: project name, environment name, service Mongo atteso.  
**STOP** se environment ≠ `produzione` (o nome commerciale confermato) · se progetto errato.

### 2.6 Checklist prerequisiti → gate nuova auth

| Check | Esito Founder (barrare) |
|-------|-------------------------|
| BitLocker Fully Encrypted + Protection On su lettera OUTDIR | ☐ |
| Spazio ≥ 200 MB | ☐ |
| railway / mongodump / mongorestore / age OK | ☐ |
| age recipient pubblico annotato offline | ☐ |
| `railway status` = progetto/env commerciali corretti | ☐ |
| Nessuno screenshot URI / password | ☐ |

Solo a checklist completa → Founder firma **nuova** auth esecuzione A2.

---

## 3. Procedura definitiva (dopo nuova auth)

### 3.0 Preparazione OUTDIR (solo BitLocker)

```powershell
$Drive = "X:"   # lettera verificata §2.1
$Stamp = Get-Date -Format "yyyyMMddTHHmmssZ"
$OutDir = Join-Path $Drive "Secure\omnia-dr\p0-$Stamp"
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
# ACL: solo il tuo utente (opzionale ma consigliato)
icacls $OutDir /inheritance:r
icacls $OutDir /grant:r "$env:USERNAME:(OI)(CI)F"
```

**STOP** se `$OutDir` non è sotto la lettera verificata BitLocker.

Fascia oraria consigliata: fuori **02:30–04:45 UTC** (trash/orphan). Non ferma gli scheduler.

### 3.1 Terminale A — tunnel (lasciare aperto)

```powershell
# Forza SSH tunnel; NON usare --no-ssh; NON abilitare TCP Proxy pubblico
railway connect MongoDB --tunnel-only -P 27017
```

Se il nome servizio Mongo è diverso, usare il nome esatto da Railway UI (es. `MongoDB`).  
Annotare **solo** `127.0.0.1` e porta locale (qui `27017`).  
Se la CLI stampa password/URI: **non** salvarli in file; dopo dump `cls` / chiudere il terminale.

### 3.2 Terminale B — credenziali senza echo

**Metodo obbligatorio:** password via SecureString; host = tunnel locale.

```powershell
$Port = 27017
$User = Read-Host "Mongo username (no echo needed)"
$PassSecure = Read-Host "Mongo password" -AsSecureString
$BSTR = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($PassSecure)
try {
  $Pass = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($BSTR)
} finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($BSTR)
}
# Costruire URI solo in memoria — NON Write-Host, NON Set-Content, NON Transcript
$Uri = "mongodb://${User}:${Pass}@127.0.0.1:${Port}/?authSource=admin"
```

Username/password: da Variables del servizio Mongo in UI Railway (**MONGOUSER** / **MONGOPASSWORD** o equivalenti) — aprire, digitare, chiudere. **Mai** `MONGO_URL` privato con host `*.railway.internal` (non funziona da Windows). **Mai** `MONGO_PUBLIC_URL` come via primaria.

### 3.3 Identity gate (prima del dump) — STOP se fallisce

```powershell
mongosh $Uri --quiet --eval "print(db.version()); printjson(db.hello()); print(db.getSiblingDB('omnia').getCollectionNames().length)"
```

| Atteso (DEC-2) | STOP se |
|----------------|---------|
| version ≈ **8.0.38** | altra major/minor inattesa |
| `setName` **assente** (standalone) | replica set inattesa senza ripiano Mode A |
| collection count **57** | conteggio ≠ 57 |

Registrare su MANIFEST solo: version, standalone sì/no, n_collections, ora Europe/Rome.  
Poi:

```powershell
Remove-Variable Pass,Uri -ErrorAction SilentlyContinue
# Ricostruire $Uri subito prima di mongodump (stesso blocco SecureString) OPPURE tenere $Uri solo fino a fine dump e azzerare
```

*(In pratica: tenere `$Uri` in memoria solo per identity + dump consecutivi, poi azzerare.)*

### 3.4 Dump

```powershell
$Archive = Join-Path $OutDir "omnia-commercial-$Stamp.archive.gz"
mongodump --uri="$Uri" --db=omnia --gzip --archive="$Archive"
$DumpExit = $LASTEXITCODE
Set-Content -Path (Join-Path $OutDir "mongodump.exit") -Value $DumpExit
# Azzera segreti
$Uri = $null; $Pass = $null; $User = $null
[GC]::Collect()
```

**STOP** se `$DumpExit -ne 0` o `(Get-Item $Archive).Length -le 0`. Eliminare archive parziale; non age; non condividere.

### 3.5 Verifiche L1–L3 (plaintext su BitLocker)

```powershell
Get-FileHash -Algorithm SHA256 $Archive | Tee-Object -FilePath "$Archive.sha256"
mongorestore --gzip --archive="$Archive" --dryRun --nsInclude="omnia.*"
# Contare namespace (metodo: mongorestore dryRun log / bsondump se disponibile)
# Annotare: size bytes, sha256, dryRun exit 0, nota "57 collection attese"
```

**PASS L2:** dryRun exit 0.  
**PASS L3:** coerenza con 57 (da dryRun / elenco ns — senza stampare documenti).

### 3.6 Cifratura age

```powershell
$Recipient = "age1..."   # sola public key offline
$AgeOut = "$Archive.age"
age -r $Recipient -o $AgeOut $Archive
Get-FileHash -Algorithm SHA256 $AgeOut | Tee-Object -FilePath "$AgeOut.sha256"
```

Verifica decrypt locale (opzionale ma consigliata) con chiave privata age **solo** su BitLocker:

```powershell
age -d -i $env:USERPROFILE\.config\age\omnia-dr.txt -o "$Archive.roundtrip" $AgeOut
(Get-FileHash $Archive).Hash -eq (Get-FileHash "$Archive.roundtrip").Hash
Remove-Item "$Archive.roundtrip" -Force
```

### 3.7 Eliminazione plaintext

```powershell
Remove-Item $Archive -Force
# Opzionale best-effort (NON garanzia su SSD): cipher /w non adatto a singolo file
# Controllare che restino: *.age, *.sha256, mongodump.exit, MANIFEST.json
```

### 3.8 MANIFEST.json (senza segreti)

Campi minimi:

- `stamp`, `mode: B`, `topology: standalone`, `mongo_version`, `collections_expected: 57`
- `archive_age_sha256`, `plaintext_sha256` (del gz prima di delete)
- `media_file_count: 0`, `media_skipped: true`
- `consistency: non_PIT_standalone`, `l4: false`
- `destination: A2_bitlocker`, `executor: founder_windows`
- **no** URI, user, password, path home completo se sensibile

### 3.9 Chiudere tunnel

Nel Terminale A: `Ctrl+C`. `cls`. Chiudere finestra.

---

## 4. Piano di arresto automatico (pre-dump)

Fermarsi **prima** di `mongodump` se:

1. BitLocker non Fully Encrypted / Protection Off  
2. `railway status` progetto/env non commerciale atteso  
3. Tunnel non su `127.0.0.1` / connect fallisce  
4. Identity gate version/topology/count fallisce  
5. Spazio &lt; 200 MB  
6. Mancano mongodump/age/railway  
7. OUTDIR non sulla lettera cifrata  
8. Credenziali non gestibili senza scrivere URI in file/log  
9. Qualsiasi dubbio che si stia usando `MONGO_PUBLIC_URL` / TCP pubblico come via primaria  

**Nessun workaround automatico.** Annotare il motivo e riaprire decisione Founder.

---

## 5. PASS / STOP post-dump

| Criterio | PASS | STOP / residuo |
|----------|------|----------------|
| L1 | exit 0 · size &gt; 0 | abort + delete parziale |
| L2 | SHA-256 + dryRun OK | non eliminare finché non capito; non dichiarare OK |
| L3 | 57 coerente | gap documentato |
| age | `.age` + hash · roundtrip opzionale OK | non cancellare plaintext finché age non OK |
| plaintext | rimosso da OUTDIR | se resta: rischio |
| L4 | — | **sempre gap** su standalone Mode B |

---

## 6. Rischi residui (onesti)

- Nessun PIT cross-collection (standalone + write attive)  
- Tunnel CLI può stampare secret in console  
- Egress Railway verso laptop (costo traffico: piccolo a ~11 MB; non quantificato in € qui)  
- SPOF disco Founder (A2) finché non c’è A1  
- `ps`/Process Explorer possono vedere argomenti se URI passato in chiaro su command line — preferire variabili d’ambiente di processo non loggate; su Windows `mongodump --uri=` resta visibile brevemente: macchina single-user, schermo non condiviso  

---

## 7. Matrice test–evidenza–verdetto (prep)

| Controllo | Evidenza | Esito prep |
|-----------|----------|------------|
| Path A2 scelto | Tunnel SSH + mongodump Windows + BitLocker | **DEFINITO** |
| Comandi Railway tunnel | docs.railway.com/cli/connect `--tunnel-only` | **VERIFICATO (docs vendor)** |
| BitLocker OUTDIR | da Founder `manage-bde -status` | **DA ESEGUIRE Founder** |
| Spazio / tool | §2 | **DA ESEGUIRE Founder** |
| Identity commerciale | mongosh version/hello/57 | **DA ESEGUIRE in auth dump** |
| Dump eseguito | — | **NO** (questo mandato) |
| Nuova auth Founder | — | **RICHIESTA** prima del dump |

---

## 8. Istruzioni Founder — un passo alla volta

1. Scegli la lettera disco e verifica BitLocker (§2.1). Se non cifrato → **fermati**.  
2. Controlla spazio ≥ 200 MB.  
3. Installa Railway CLI, MongoDB Database Tools, age; genera chiave age se manca.  
4. `railway login` + `railway link` al progetto/env commerciali; controlla `railway status`.  
5. Compila la checklist §2.6 e **scrivi la nuova autorizzazione** esplicita all’esecuzione A2 (questo runbook).  
6. Solo dopo auth: apri Terminale A → tunnel.  
7. Terminale B → SecureString → identity gate → se OK, dump.  
8. SHA-256 → dryRun → age → cancella `.archive.gz`.  
9. Chiudi tunnel; conserva `.age` + hash + MANIFEST su BitLocker.  
10. Non caricare su R2 finché non c’è auth A1 separata.

---

## 9. Decisione

| Domanda | Risposta |
|---------|----------|
| A2 pronta come **procedura**? | **Sì** — percorso concreto scelto e documentato |
| A2 pronta all’**esecuzione** ora? | **No** — manca verifica BitLocker/tool Founder + **nuova** firma |
| Cursor può eseguire? | **No** — fuori scope A2 (disco VM non cifrato) |
