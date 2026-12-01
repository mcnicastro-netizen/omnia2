# EXT-001 — Runbook A2 Windows · VeraCrypt su Toshiba (NTFS)

**Stato:** procedura **pronta per verifica manuale Founder** · dump **NON autorizzato**  
**Sostituisce (per PC Founder Win10 Home):** requisito BitLocker in `EXT001-A2-WINDOWS-BITLOCKER-RUNBOOK.md` (conservato come storico)  
**Esecutore:** Founder · **non** Cloud Agent  
**Hardware:** SSD `C:` non cifrato · Toshiba esterno `D:` NTFS (~3,63 TB liberi) · **nessuna** formattazione di `D:` · **nessuna** cancellazione file esistenti  
**Cifratura a riposo A2:** **file-container VeraCrypt** su `D:` → montato come lettera virtuale (es. `V:`) solo durante l’operazione  

Questo documento **non** autorizza dump, tunnel, installazione o creazione del contenitore. Solo analisi + procedura.

---

## 0. Decisione tecnica

| Domanda | Esito |
|---------|--------|
| VeraCrypt file-container su Win10 Home + Toshiba NTFS è compatibile con EXT-001 A2? | **Sì**, con mitigazioni anti-leak su `C:` |
| Sostituisce BitLocker su questo PC? | **Sì** (Win10 Home non offre BitLocker completo come Pro) |
| Raccomandata? | **Sì — A2 VeraCrypt pronta per verifica manuale Founder** |
| Dump autorizzato ora? | **No** |

Fonti vendor: [Supported OS](https://veracrypt.io/en/Supported%20Operating%20Systems.html) (Windows 10 1809+) · [Creating New Volumes](https://veracrypt.io/en/Creating%20New%20Volumes.html) · [Beginner’s Tutorial](https://veracrypt.io/en/Beginner's%20Tutorial.html) · [Data Leaks](https://veracrypt.io/en/Data%20Leaks.html) · [How to Back Up Securely](https://veracrypt.io/en/How%20to%20Back%20Up%20Securely.html).

---

## 1. Analisi tecnica (10 punti)

### 1.1 Compatibilità VeraCrypt ↔ Windows 10 Home

VeraCrypt supporta **Windows 10 1809+** (x64). Home è incluso per **uso normale** (installazione driver + mount/create **file container**).  
**Nota:** la *system encryption* del disco di boot è un altro prodotto; qui si usa **solo** un contenitore file — adatto a Home.

Installazione iniziale richiede privilegi amministratore (driver). Dopo l’install, mount/dismount e create container file sono usabili dall’utente.

### 1.2 Affidabilità contenitore su disco esterno NTFS

Modello standard e supportato: il contenitore è **un file** sul filesystem host (`D:\…\omnia-dr.hc`). NTFS su Toshiba è idoneo come host.  
Prestazioni e rischio dipendono da cavo USB, alimentazione, non rimozione a caldo durante I/O.

### 1.3 Creazione senza formattare `D:` e senza toccare file esistenti

**Sì:** wizard “Create an encrypted file container” → **Select File** → path **nuovo** (file che **non esiste**).  
VeraCrypt **crea** quel file; **non** formatta la partizione `D:`.

**CRITICO (vendor):** se selezioni un **file già esistente**, viene **sovrascritto e perso** (non “cifrato”).  
Checklist: nome nuovo, cartella vuota dedicata opzionale (crea solo la cartella, non cancella altro).

### 1.4 Dimensione minima contenitore

| Voce | Bound |
|------|--------|
| Mongo misurato | ≈ 11 MB |
| Dump gzip + age + MANIFEST + chiave age + margine | ≪ 100 MB tipico |
| **Size contenitore consigliata** | **512 MB** (minimo pratico **256 MB**; **1 GB** se si vuole respiro senza costo rilevante su 3,63 TB) |

**Non** usare opzione **Dynamic** (sparse): peggior sicurezza/performance; rischio corruzione se host pieno ([Creating New Volumes](https://veracrypt.io/en/Creating%20New%20Volumes.html)).  
**Preferire Quick Format OFF** (riempimento random; più lento, più corretto per sicurezza).

### 1.5 Disconnessione accidentale Toshiba

Se USB si stacca a volume **montato** durante scrittura: rischio **corruzione del filesystem interno** del volume VeraCrypt (e/o header).  
Mitigazione: non spostare il cavo; dismount **prima** di staccare; tenere **copia del file `.hc` a riposo** (backup §7).

### 1.6 Interruzione durante scrittura

| Fase | Effetto | Azione |
|------|---------|--------|
| Creazione `.hc` interrotta | file parziale inutile | eliminare **solo** quel file nuovo; riprovare |
| `mongodump` interrotto | archive incompleto | delete archive; non age; non dichiarare PASS |
| `age` interrotto | `.age` parziale | delete `.age` parziale; plaintext ancora su `V:` finché non ripeti age |

### 1.7 Chiusura / smontaggio sicuro

1. Chiudere programmi che usano `V:` (PowerShell, Explorer su `V:`).  
2. VeraCrypt → seleziona volume → **Dismount** (non Force salvo emergenza).  
3. Attendere conferma.  
4. Solo dopo: rimuovere Toshiba in sicurezza da Windows.

Force Unmount: rischio perdita dati non flushati — **STOP** salvo hang.

### 1.8 Backup e recupero del contenitore

A volume **smontato**:

- Copiare l’intero file `omnia-dr.hc` su un secondo supporto cifrato / offline.  
- Opzionale: VeraCrypt **Tools → Backup Volume Header** (header).  
- Restore: rimontare la copia; oppure ripristinare header se header primario danneggiato (procedura vendor).  
Backup “sicuro” file-by-file: montare volume principale + volume backup e copiare contenuti ([How to Back Up Securely](https://veracrypt.io/en/How%20to%20Back%20Up%20Securely.html)).

### 1.9 Rischi perdita / corruzione

| Rischio | Mitigazione |
|---------|-------------|
| Password/keyfile dimenticata | **Irrecuperabile** — password manager offline / foglio cassaforte |
| Sovrascrittura file errato in create | Solo path nuovo |
| USB yank | Dismount prima; backup `.hc` |
| Solo una copia `.hc` | Seconda copia offline del contenitore |
| Wear-leveling SSD Toshiba | Limitazione fisica: wiping singolo file non garantito; cifratura volume = controllo primario |
| Leak su `C:` (pagefile, hibernation, TEMP, Recent) | §3 mitigazioni obbligatorie |

**Cifrato ≠ immune da leak OS** ([Data Leaks](https://veracrypt.io/en/Data%20Leaks.html)).

### 1.10 Compatibilità `mongodump` / `mongorestore` / `age` / SHA-256

Sì: una volta montato, `V:` è un volume Windows normale.  
OUTDIR = `V:\omnia-dr\p0-…`.  
`Get-FileHash -Algorithm SHA256` OK.  
Nessuna modifica ai tool Mongo/age richiesta.

---

## 2. Architettura

```
[Mongo Railway privato]
        │  SSH tunnel Railway CLI
        ▼
[127.0.0.1 sul PC Founder]
        │  mongodump (TMP/TEMP → V:\)
        ▼
[V: volume VeraCrypt]  ← plaintext temporaneo + age key
        │  SHA-256 · mongorestore --dryRun · age
        ▼
[V:] resta .age + .sha256 + MANIFEST + age-key
        │  delete plaintext .archive.gz
        ▼
Dismount VeraCrypt → file D:\…\omnia-dr.hc a riposo (cifrato)
```

**`C:` non deve contenere** dump plaintext, chiave age privata, né `%TEMP%` di sessione con dati dump.

Rete / Mongo: identici al runbook BitLocker (tunnel `--tunnel-only`, no Mongo pubblico).

---

## 3. Sicurezza e errori (PASS/STOP)

### 3.1 Minacce e controlli

| Area | Controllo |
|------|-----------|
| File temporanei Windows | Prima del dump: `$env:TEMP=$env:TMP='V:\tmp'; New-Item …` nella **stessa** sessione PowerShell del dump |
| PowerShell history | `Set-PSReadLineOption -HistorySaveStyle SaveNothing` in sessione; niente `Start-Transcript` |
| Argomenti processo | URI in memoria; macchina single-user; no screen share |
| Credenziali Mongo | SecureString; no file su `C:`/`D:` host |
| Sospensione / ibernazione | **Disabilitare ibernazione** per la sessione o non ibernare a volume montato (`powercfg /hibernate off` richiede admin — Founder decide; minimo: non chiudere coperchio / sleep durante dump) |
| USB disconnect | STOP + non Force; verificare integrità dopo remount |
| Force close VeraCrypt | Evitare; se capita: remount, verificare file, ripartire da dump se corrotti |
| Errore mongodump | exit ≠ 0 → delete parziale → STOP |
| Interruzione age | delete `.age` parziale → ripetere age prima di cancellare plaintext |
| Recuperabilità | `.hc` backup + `.age` + recipient/private key dentro `V:` |

### 3.2 Chiave age

| Asset | Dove |
|-------|------|
| `age-keygen` output (privata) | **Solo** su `V:\keys\omnia-dr.txt` (dentro VeraCrypt) |
| Public recipient | Annotazione offline + copia su `V:\keys\` |
| Vietato | Chiave privata su `C:` in chiaro, OneDrive, email, chat |

### 3.3 STOP automatici (pre-dump)

1. VeraCrypt non montato / `V:` assente  
2. OUTDIR non sotto `V:`  
3. `$env:TEMP` non punta a `V:\tmp`  
4. File `.hc` non su `D:` o Toshiba assente  
5. Identity Mongo ≠ DEC-2 (8.0.38 / standalone / 57)  
6. Spazio libero **dentro** `V:` &lt; 200 MB  
7. Tentativo di scrivere archive su `C:` o `D:\` fuori dal volume montato  
8. Credenziali non gestibili senza file plaintext  

Nessun workaround automatico.

---

## 4. Requisiti software / hardware

| Requisito | Note |
|-----------|------|
| Windows 10 Home x64 ≥ 1809 | Verificato elenco OS VeraCrypt |
| Toshiba `D:` NTFS | ~3,63 TB liberi — OK |
| VeraCrypt (release stabile corrente da veracrypt.io) | Verificare firma/checksum vendor in installazione Founder |
| Railway CLI, mongodump, mongorestore, age, mongosh | Come runbook BitLocker |
| Privilegi admin | Per install VeraCrypt (e create NTFS *interno* al container se richiesto) |

---

## 5. Creazione contenitore (Founder — **dopo** guida passo-passo; **non** in questo ciclo agent)

Istruzioni sintetiche (nessuna password richiesta in chat):

1. Installa VeraCrypt da sito ufficiale (checksum).  
2. **Create Volume** → *Create an encrypted file container* → *Standard VeraCrypt volume*.  
3. **Select File** → es. `D:\OMNIA-DR\omnia-ext001.hc` — file **nuovo**; cartella `OMNIA-DR` creata vuota se serve (**non** selezionare file esistenti del Toshiba).  
4. Algoritmo: AES (o default wizard) · Hash: SHA-512 o default sicuro.  
5. Size: **512 MB** (o 1 GB).  
6. Password forte (o password + keyfile salvato **solo** dentro procedure sicure Founder).  
7. Filesystem **interno**: NTFS · **Quick Format OFF** · **Dynamic OFF**.  
8. Muovere mouse per entropy → Format.  
9. **Non** formatta `D:`; gli altri file Toshiba restano intatti.

Verifica cifratura: montare con password → appare `V:` · creare file test · dismount · file test non leggibile da Explorer su `D:` senza mount.

---

## 6. Procedura dump (solo dopo **nuova** auth Founder)

### 6.0 Preflight sessione

1. Collega Toshiba · verifica lettera `D:`.  
2. Monta `omnia-ext001.hc` → es. `V:` · opzione **Mount as removable medium** consigliata (riduce leak Event Log NTFS su Win recenti).  
3. Crea `V:\tmp`, `V:\keys`, `V:\omnia-dr\`.  
4. Se manca: `age-keygen -o V:\keys\omnia-dr.txt` (privata solo su `V:`).  
5. PowerShell:

```powershell
Set-PSReadLineOption -HistorySaveStyle SaveNothing
New-Item -ItemType Directory -Force -Path V:\tmp | Out-Null
$env:TEMP = 'V:\tmp'
$env:TMP  = 'V:\tmp'
# STOP se (Get-PSDrive V) assente
```

### 6.1–6.9 Dump / verify / age

Identici allo spirito del runbook BitLocker, con OUTDIR su `V:`:

- Tunnel: `railway connect MongoDB --tunnel-only -P 27017`  
- SecureString → URI `127.0.0.1`  
- Identity gate DEC-2  
- `mongodump --db=omnia --gzip --archive=V:\omnia-dr\p0-…\….archive.gz`  
- SHA-256 · `mongorestore --dryRun`  
- `age -r <recipient> -o ….age` · delete plaintext  
- MANIFEST su `V:` · **Dismount** VeraCrypt · (opzionale) copia `.hc` backup offline  

Media: skip (0 file).

Comandi PowerShell dettagliati: riusare §3 del file BitLocker sostituendo la lettera BitLocker con `V:`.

---

## 7. Backup del contenitore e ripristino

### Backup (volume smontato)

```text
Copiare D:\OMNIA-DR\omnia-ext001.hc  →  secondo supporto offline
```

Verificare size/hash del `.hc` (hash del contenitore ≠ hash del dump).  
Opzionale: Backup Volume Header da VeraCrypt UI.

### Ripristino

1. Ripristinare file `.hc` (e header se serve).  
2. Montare con password/keyfile.  
3. Recuperare `.age` / MANIFEST / age private key da `V:`.  
4. Decrypt age → `mongorestore` su ambiente **isolato** (EXT-003 — auth separata; **non** su commerciale).

---

## 8. Istruzioni Founder — un passo alla volta (verifica, non dump)

1. Leggi questo runbook e la nota di sostituzione sul file BitLocker.  
2. Conferma: Win10 Home · `C:` non cifrato · Toshiba `D:` NTFS · spazio OK · **non** formattare.  
3. (Ciclo successivo, con guida) Installa VeraCrypt · crea **solo** file container nuovo su `D:`.  
4. Monta · verifica lettera `V:` · imposta TEMP su `V:\tmp` · genera age key su `V:\keys`.  
5. Checklist §9 → poi eventuale **nuova** firma dump.  
6. Non condividere password VeraCrypt, age private key, URI Mongo.

---

## 9. Checklist prerequisiti → gate nuova auth dump

| Check | ☐ |
|-------|---|
| Contenitore creato su path **nuovo** (nessun file Toshiba sovrascritto) | |
| Size ≥ 256 MB (consigliato 512 MB); Dynamic OFF; Quick Format OFF | |
| Mount OK come `V:` (o lettera scelta) | |
| `V:\tmp` = TEMP/TMP di sessione | |
| age key **solo** su `V:\keys` | |
| railway / mongodump / mongorestore / age / mongosh OK | |
| Toshiba non scollegabile a caso durante sessione | |
| Nessun dump ancora eseguito | |

---

## 10. Matrice test–evidenza–verdetto

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| Win10 Home supportato | VeraCrypt Supported OS | **PASS (docs)** |
| Container senza format `D:` | Beginner’s Tutorial / Creating Volumes | **PASS (docs)** |
| Non tocca file esistenti | Path file **nuovo**; overwrite solo se file esistente selezionato | **PASS con disciplina Founder** |
| Size vs ~11 MB DB | Bound 512 MB ≫ need | **PASS (stima)** |
| USB disconnect / interrupt | Analisi §1.5–1.6 + STOP | **MITIGATO / residuo** |
| Dismount sicuro | UI Dismount | **PASS (procedura)** |
| Backup `.hc` | Vendor backup guide | **PASS (procedura)** |
| Leak su `C:` | Data Leaks vendor | **RESIDUO** — mitigato TEMP/V: / no hibernate / no history |
| mongodump/age/SHA | Volume Windows standard | **PASS (design)** |
| Dump eseguito | — | **NO** |
| Auth dump | — | **NON concessa in questo ciclo** |

---

## 11. Rischi residui (onesti)

- Leak metadati Windows su `C:` (Recent, prefetch, shellbags) anche senza dump su `C:`  
- Pagefile/hibernation possono contenere frammenti se il PC dorme a volume montato  
- Un solo Toshiba = SPOF fisico (+ bisogno copia `.hc`)  
- Password VeraCrypt persa = dati irrecuperabili  
- Mode B standalone = **no L4 / no PIT**  
- Tunnel CLI può stampare secret in console  

---

## 12. Decisione finale

**A2 VeraCrypt pronta per verifica manuale Founder.**

Non “pronta all’esecuzione dump” finché: contenitore creato e checklist §9 compilata + **nuova** firma esplicita.  
Alternativa BitLocker: non applicabile in modo pulito su Win10 Home senza upgrade OS — **non** raccomandata come path primario su questo PC.
