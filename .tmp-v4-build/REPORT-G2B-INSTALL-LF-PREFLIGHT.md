# REPORT — G2-B PRE-FLIGHT `install_lf.py`

Data locale: 2026-12-03  
Fase Static Checker V6: **CHIUSA** (PASS CON LIMITAZIONI)  
Questo incarico: **sola review pre-esecuzione** — script **non eseguito**

---

## A. Verdetto

### **READY FOR FOUNDER AUTHORIZATION**

Nessun blocker P0/P1 non documentato nel perimetro esaminato.  
Operazioni e conseguenze sono circoscritte, comprensibili e fail-closed.

**Questo NON è un’autorizzazione all’esecuzione.**  
Serve firma Founder separata, con il testo della richiesta in §H.

Residui accettabili (non bloccanti per READY, obbligatori in STOP/auth):

1. Soft-degrade `hasattr(os, "O_NOFOLLOW")` — su WSL/Linux tipicamente presente; senza flag, open meno protetta (già INFO in V6).
2. `NOTE_PARTIAL_WRITE_RISK` — crash/kill in Phase 3 può lasciare un sottoinsieme di file in `/tmp` (e un file appena creato può restare parziale se fallisce `write_all` senza unlink).
3. Runtime FS/kernel non dimostrabile staticamente.

---

## B. Integrità e hash

| Artefatto | SHA-256 | Note |
|-----------|---------|------|
| `install_lf.py` | `8672952bdbdacdc30cca5240ac76c81089b19d42f9c0a26808b13452b3635743` | 8762 byte, 256 righe |
| Percorso script | `/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/install_lf.py` | |
| `SRC_DIR` | `/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build` | |
| `DST_DIR` | `/tmp` | |

### Sorgenti allowlist — presenza (sola lettura, pre-flight)

Tutti e 12 i nomi in `ALLOWED_NAMES` risultano **presenti** sotto `SRC_DIR` (verifica esistenza file; assenza avrebbe causato `STOP:SRC_OPEN_FAILED` prima di ogni scrittura).

| Nome | Stato |
|------|--------|
| `run_v4_suite.sh` | presente |
| `g2b_mongo_ro_local_tests_v4.sh` | presente |
| `g2b_mongo_ro_run_v4.sh` | presente |
| `g2b_mongo_ro_scrub_v4.py` | presente |
| `g2b_mongo_ro_identity_assert_v4.py` | presente |
| `g2b_mongo_ro_agg_static_check_v4.py` | presente |
| `g2b_v4_make_fixtures.py` | presente |
| `g2b_mongo_ro_agg_v4.js` | presente |
| `g2b_mongo_ro_stdin_probe_v4.js` | presente |
| `g2b_mongo_ro_meta_io_v4.py` | presente |
| `probe_debug.sh` | presente |
| `debug_v4.py` | presente |

---

## C. Ricostruzione delle operazioni

### Flusso

1. **Root check:** `SRC_DIR` / `DST_DIR` non devono essere symlink → altrimenti `STOP:ROOT_SYMLINK`.
2. **Phase 1 (sola lettura):** per ogni `ALLOWED_NAMES`: validazione nome, `assert_under_dir`, `read_source_secure`, `normalize_lf`, hash raw/LF. **Nessuna scrittura.** Se manca una sorgente → STOP.
3. **Phase 2 (sola lettura dst):** per ogni dst: symlink → STOP; assente → coda write; regolare uguale a LF → skip `ALREADY_INSTALLED`; diverso → `STOP:TARGET_CONFLICT`.
4. **Phase 3 (scritture):** solo coda; re-check allowlist/path/symlink/lstat; `open_excl_write` (`O_CREAT|O_EXCL|O_NOFOLLOW` se disponibile, mode `0o600`, `write_all`, `fsync`).
5. **Phase 4:** rilettura sicura + confronto SHA-256 LF; mismatch → STOP. Stampa `INSTALL_LF_OK` + `NOTE_PARTIAL_WRITE_RISK`.

### Dipendenze di codice

Solo stdlib: `errno`, `hashlib`, `os`, `stat`, `sys`, `pathlib`.  
**Nessun** import di probe/meta_io/runner. I file allowlist sono **payload** da copiare, non moduli importati da `install_lf.py`.

---

## D. Matrice rischio / protezione / evidenza / verdetto

| # | Operazione | Dove | Sorgente | Destinazione | Effetto | Protezione | Effetto collaterale | Review |
|---|------------|------|----------|--------------|---------|------------|---------------------|--------|
| 1 | Lettura sorgenti allowlist | `read_source_secure` | `SRC_DIR/name` | — | bytes in memoria | `O_RDONLY` (+`O_NOFOLLOW` se hasattr), fstat REG, identity, size, close in finally; reject symlink | TOCTOU `is_symlink` pre-open mitigato da NOFOLLOW sull’open | **OK** |
| 2 | Confining path | `assert_under_dir` | src/dst | parent resolve | STOP se escape | `resolve` parent == root; allowlist su DST | Dipende da risoluzione FS | **OK** |
| 3 | Normalizzazione LF | `normalize_lf` | raw bytes | — | `\r\n`/`\r` → `\n` | Solo in memoria finché non scritto | Cambia hash rispetto al raw; contenuto logico preservato per testo | **OK** (atteso) |
| 4 | Confronto dst esistente | Phase 2 + `read_source_secure(dst)` | `/tmp/name` | — | skip o STOP | no overwrite cieco; conflict → STOP | Legge `/tmp/name` se esiste | **OK** |
| 5 | Create esclusiva | `open_excl_write` | — | `/tmp/name` | nuovo file 0600 | `O_EXCL`+`O_CREAT`+`O_NOFOLLOW`?, EEXIST/ELOOP/FileExistsError → STOP | File creato prima del write completo | **OK con residuo** (§F) |
| 6 | Scrittura | `write_all` | norm bytes | fd | tutti i byte + fsync | short-write → STOP | Fallimento post-create senza unlink → file parziale in `/tmp` | **OK con residuo** |
| 7 | Post-check hash | Phase 4 | `/tmp/name` | — | verifica sha LF | mismatch → STOP | — | **OK** |
| 8 | Output | `print` | — | stdout/stderr | nomi, size, sha, STOP codes | no path `.env`; no dump body file | sha non sono secret | **OK** |
| 9 | Rete / subprocess | — | — | — | nessuno | nessun import rete/subprocess | — | **OK** |
| 10 | Traverse / `..` | nome allowlist | — | — | rifiuto `..` `/` `\` | `INVALID_NAME` / allowlist | — | **OK** |

### Checklist §4 (1–16) — sintesi

| Domanda | Esito |
|---------|--------|
| 1 File letti | Solo `SRC_DIR`×allowlist; in Phase 2/4 anche `/tmp`×allowlist se presenti |
| 2 File creati | Solo `/tmp/<ALLOWED_NAMES>` assenti e in coda write |
| 3 Modify/overwrite | **No overwrite**; conflict → STOP; match → skip |
| 4 Directory | Solo `SRC_DIR` e `/tmp` (file, non mkdir) |
| 5 Path traversal | Bloccato (nome + resolve parent) |
| 6 Symlink/TOCTOU | Reject symlink; open NOFOLLOW/EXCL; TOCTOU pre-check residuo mitigato |
| 7 O_NOFOLLOW/EXCL/fallback | EXCL sempre; NOFOLLOW se hasattr (soft-degrade documentato) |
| 8 No-overwrite effettivo | Sì (EXCL + conflict) |
| 9 Conflict → stop | Sì `TARGET_CONFLICT` |
| 10 LF inatteso | Solo newline; binari con CR alterati — payload V4 sono testo/script |
| 11 Hash src/dst | Stampati; postcheck sha LF su written/existing |
| 12 Errori / parziali | Sì rischio Phase3 / write mid-file — documentato |
| 13 Cleanup eccezione | `close` in finally su fd; **no unlink** del target creato |
| 14 Permessi | create `0o600`; no chmod dir |
| 15 Log/secret | Codici STOP + metadati/hash; no body |
| 16 Confine percorsi | Sì allowlist + root fissi |

---

## E. Dipendenze raggiungibili

| Tipo | Elemento | Ruolo |
|------|----------|--------|
| Script | `install_lf.py` | unico eseguibile proposto |
| Stdlib | os/stat/hashlib/pathlib/errno/sys | I/O e hash |
| Payload (non importati) | 12 file `ALLOWED_NAMES` sotto SRC_DIR | copiati come LF in `/tmp` |
| Non raggiungibili da questo script | Railway, Mongo, `.env`, probe execution, runner | non invocati |

---

## F. Limiti e incertezze

1. **Partial Phase3 / no unlink on write fail** — residuo operativo; va gestito nelle condizioni di STOP/auth (cleanup manuale allowlist in `/tmp` se STOP dopo WROTE parziali).
2. **Soft-degrade O_NOFOLLOW** — accettabile su Linux/WSL; non equivalenza universale.
3. **`/tmp` multiutente** — mitigato da EXCL/NOFOLLOW/0600; non elimina race ambientali generiche.
4. **Installare ≠ autorizzare esecuzione** dei payload (probe/suite restano vietati).
5. V6 non elevava a FAIL critico l’assenza di unlink-on-failure — **discrepanza minore** rispetto all’igiene operativa; non contraddice i PASS strutturali su open/fstat/write.

---

## G. Condizioni di STOP (per eventuale run)

Arrestare e **non** riprovare alla cieca se appare:

- qualsiasi riga `STOP:*`
- `TARGET_CONFLICT` / `TARGET_RACE_OR_EXISTS` / `POSTCHECK_*`
- exit code ≠ 0
- assenza di `INSTALL_LF_OK`

In caso di STOP a metà Phase3: **non** lanciare probe; ispezionare `/tmp` per nomi allowlist; cleanup manuale solo dei file allowlist creati da questa run, se Founder lo autorizza separatamente.

---

## H. Richiesta di autorizzazione Founder (testo pronto)

```text
OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE / ESECUZIONE CONTROLLATA

Oggetto: UNA sola esecuzione locale di install_lf.py (V4 LF installer).
Nessun probe, runner, suite, mongosh, Railway, Mongo, tunnel, .env, Git.

1) Script autorizzato (unico)
   Percorso: /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/install_lf.py
   SHA-256:  8672952bdbdacdc30cca5240ac76c81089b19d42f9c0a26808b13452b3635743
   Verificare l'hash IMMEDIATAMENTE PRIMA del comando. Se diverso: STOP.

2) Comando esatto
   wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/install_lf.py

3) Sorgenti ammesse (sola lettura)
   Directory: /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build
   Solo i 12 nomi ALLOWED_NAMES definiti nello script (suite/runner/scrub/identity/agg/fixtures/js/meta_io/probe_debug/debug_v4).

4) Destinazioni ammesse (create-only / skip se identici)
   Directory: /tmp
   Solo /tmp/<stesso nome allowlist>
   Mode attesa create: 0600
   Vietato: qualsiasi altro path; overwrite di contenuti diversi; follow symlink.

5) Effetti ammessi
   - Lettura sorgenti allowlist
   - Conversione LF in memoria
   - Skip se /tmp/name già uguale ai bytes LF
   - Create esclusiva di file mancanti + write + fsync
   - Stampa SRC/ALREADY_INSTALLED/WROTE/VERIFIED/INSTALL_LF_OK e NOTE_PARTIAL_WRITE_RISK
   - Exit 0 solo con INSTALL_LF_OK

6) Effetti vietati (restano NON autorizzati)
   - Eseguire probe_debug.sh, meta_io, runner, suite, mongosh
   - Railway / Mongo / tunnel / .env / Toshiba / VeraCrypt / Git
   - Modificare file sotto .tmp-v4-build o fuori allowlist /tmp
   - Seconda esecuzione “per forzare” dopo CONFLICT senza nuova auth

7) Verifiche obbligatorie
   PRIMA:
     wsl sha256sum /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/install_lf.py
     (deve coincidere con l’hash sopra)
   DOPO (exit 0):
     - presenza riga INSTALL_LF_OK
     - per ogni WROTE/VERIFIED: wsl sha256sum /tmp/<name> confrontato con sha_lf stampato
     - nessun STOP:*
   Se exit ≠ 0 o STOP:*: non procedere al probe; reportare output integrale.

8) Output atteso (esito felice)
   PRECHECK_SOURCES_OK 12
   linee SRC\t...
   eventuali ALREADY_INSTALLED\t...
   eventuali WROTE\t... / VERIFIED\t...
   INSTALL_LF_OK wrote=N skipped=M
   NOTE_PARTIAL_WRITE_RISK crash_during_phase3_may_leave_subset_written

9) Comportamento errore
   Qualsiasi STOP:* o eccezione → exit 1, nessuna auth implicita a cleanup o retry.
   Residuo possibile: sottoinsieme file in /tmp; gestito solo con auth Founder successiva.

Firma richiesta: esecuzione SINGOLA del comando al punto 2, niente altro.
```

---

## I. Prossimo step verso prova dal vivo

1. Founder firma (o rifiuta) l’auth §H.  
2. Se firmata: **una** esecuzione del comando + verifiche hash post.  
3. Solo dopo esito felice documentato: **nuova** auth separata per `probe_debug.sh` (non inclusa qui).  
4. Runner/suite/Production: fasi successive distinte.

---

## Dichiarazioni

- `install_lf.py` **non eseguito**
- Nessun helper/probe/runner eseguito
- Nessuna modifica agli helper V4/V5/V6 oltre la creazione di questo report
- Nessun accesso remoto / `.env` / Git

**STOP.**
