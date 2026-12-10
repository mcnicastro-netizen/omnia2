# REPORT — G2-B V5.1.3 Installation and Postcheck (STEP G2B-07)

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — STEP G2B-07**  
Probe / mongosh: **NON eseguiti**

---

## 1. Verdetto finale

### PASS — V5.1.3 installata e verificata localmente

| Significato | Non significa |
|-------------|---------------|
| I03 risolto strutturalmente (evidenze preservate) | Probe superato |
| Suite pertinenti verdi | Accesso Mongo autorizzato |
| Install exclusiva + postcheck PASS | G2-B concluso |

---

## 2. Checkpoint iniziale e preservazione

| Controllo | Esito |
|-----------|-------|
| Hash V5.1.2 staging = attesi G2B-06 | **PASS** |
| Hash FAIL report `b342a83d…` | **PASS** |
| Hash V5.1.3 staging = attesi G2B-06 | **PASS** |
| `/tmp/g2b-mongo-v5-1-2` presente (evidenza) | **PASS** (conservato) |
| `/tmp/g2b-mongo-v5-1-3` assente pre-install | **PASS** |
| Destinazioni individuali V5.1.3 assenti pre-install | **PASS** |

Fingerprint OUT_DIR V5.1.2 pre/post install:  
`e34db3fb68f96016204bd95e57ea1f154094b2853c0bacd27a93b94c572b8a45` — **IDENTICO**.

---

## 3. Diagnosi dimostrata di I03

### Codice

`test_probe_load_telemetry_v5_1_2.py`:

```python
def test_I03_outdir_not_created(self) -> None:
    self.assertFalse(os.path.lexists(V512))  # V512=/tmp/g2b-mongo-v5-1-2
```

e `main()`:

```python
if os.path.lexists(V512):
    print("UNEXPECTED_OUT_DIR", V512)
    return 1
```

### Precondizione originale

Dopo la suite unitaria (che monkeypatcha `ALLOWED_OUT_DIR` su fixture temporanee), l’OUT_DIR **operativo** non deve essere stato creato/scritto dai test.

### Perché falliva dopo il probe FAIL

L’OUT_DIR esiste per l’**esecuzione probe autorizzata V5.1.2**, non perché la suite lo abbia creato. I03 nella forma “assenza assoluta” **conflaziona** evidenza storica e isolamento dei test.  
Non è un falso positivo sul fatto “OUT esiste”; è un **accoppiamento improprio** tra controllo di isolamento e stato post-probe.

### Rischio collisione

Un installer/test che cancellasse OUT_DIR V5.1.2 o richiedesse la sua assenza per installare V5.1.3 distruggerebbe evidenze e mischierebbe generazioni.  
V5.1.3 usa namespace esclusivo `/tmp/g2b-mongo-v5-1-3` e helper `*_v5_1_3*`; reject esplicito di path V5.1.2.

### Risoluzione strutturale (senza modificare V5.1.2)

1. Artefatti/test V5.1.2 **immutati**.
2. Runner G2B-07: esegue i **28** test logici V5.1.2 escludendo solo la forma absolute-absence di I03.
3. Sostituzione strutturale: **fingerprint content** OUT_DIR V5.1.2 prima/dopo → deve restare identico (nessuna mutazione dalla suite).
4. Aspettativa di sicurezza STOP su destinazione preesistente trasferita/verificata sull’**installer V5.1.3** (`STOP:DEST_EXISTS`, `STOP:OUT_DIR_EXISTS` solo per v5-1-3).

V5.1.2 file hash invariato: `8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206`.

---

## 4. Correzioni applicate

| Elemento | Azione |
|----------|--------|
| V5.1.2 codice/test/report FAIL | **nessuna modifica** |
| `_install_v5_1_3_exclusive.py` | nuovo installer O_EXCL create-only |
| `test_g2b07_i03_installer_collision.py` | I03 strutturale + adversarial installer + collision |
| OUT_DIR V5.1.2 | **non cancellato** |

---

## 5. Matrice requisito / test / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| I03 strutturale senza cancellare evidenze | fingerprint stabile; 28/28 logici | **PASS** |
| V5.1.3 namespace esclusivo | path-lock + reject V5.1.2 | **PASS** |
| STOP dest/OUT preesistenti | test adversarial installer | **PASS** |
| STOP symlink dest | test symlink | **PASS** |
| Nessuna scrittura V5.1.2 | forbidden list + post hash | **PASS** |
| Gate invariato | suite V5.1.3 gate tests | **PASS** |
| Install una volta O_EXCL | log INSTALL_OK | **PASS** |
| Postcheck hash/mode/LF/bash -n | matrice §9 | **PASS** |
| Nessun probe | divieto rispettato | **PASS** |

---

## 6. Risultati suite

### A — G2B-07 I03/installer/collision

```text
comando: python3 .tmp-v4-build/test_g2b07_i03_installer_collision.py
tests: 11
PASS: 11
FAIL: 0
exit: 0
```

Include: 28 test logici V5.1.2 (I03 absolute skipped) + fingerprint OUT invariato.

### B — Suite avversariale V5.1.3

```text
comando: python3 .tmp-v4-build/test_scrub_telemetry_v5_1_3_synthetic.py
tests: 34
PASS: 34
FAIL: 0
exit: 0
```

### C — Suite V5.1.2 grezza (`main` originale)

Non usata come gate di chiusura: `main()` restituisce 1 se OUT storico esiste, per design conflazionante.  
Gate sostitutivo: §6.A (28/28 + fingerprint). File V5.1.2 non alterato.

---

## 7. Hash SHA-256

### Staging V5.1.3 / installer / test

| Artefatto | SHA-256 |
|-----------|---------|
| `g2b_mongo_ro_scrub_v5_1_3.py` | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` |
| `g2b_mongo_ro_meta_io_v5_1_3.py` | `09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182` |
| `g2b_mongo_ro_load_telemetry_v5_1_3.py` | `8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6` |
| `probe_debug_v5_1_3.sh` | `1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a` |
| `_install_v5_1_3_exclusive.py` | `66ea9999c7b26ade803402cc9bbaaee548b0e2c701424efe3af956980f89d613` |
| `test_g2b07_i03_installer_collision.py` | `3ca561fd4aa4c5e1f11014fe78e215594532152bf614dd4edc57e87b51d69e93` |
| `test_scrub_telemetry_v5_1_3_synthetic.py` | `b2992b326d1620278cdc64eaabcbe373f0f5a3456ea3ab2e9a1c21f08fffae02` |

### Installati in `/tmp` (devono coincidere con staging)

| Destinazione | Mode | SHA-256 |
|--------------|------|---------|
| `/tmp/g2b_mongo_ro_scrub_v5_1_3.py` | `0o600` | `6c17ff21d54ff65cbfc98287ba4c7f73189f4dfa4cf1892e8d0a5ccea3ce5249` |
| `/tmp/g2b_mongo_ro_meta_io_v5_1_3.py` | `0o600` | `09b3f7ca4135feb3e032c9a49cb45e36bdaf1af7f3b6ad425c63c9a2e7c44182` |
| `/tmp/g2b_mongo_ro_load_telemetry_v5_1_3.py` | `0o600` | `8c1c94a90e1b17a1884e3819125fa90ed7792599aff986811d83032344bad6f6` |
| `/tmp/probe_debug_v5_1_3.sh` | `0o700` | `1cef3bcc170d36e4f4f4440a2aacaadef4b766b9bc53ad80fd569bdaa6663f0a` |

Match staging↔/tmp: **YES** (scrub/meta/tele/probe).

### V5.1.2 immutabile

| Artefatto | SHA-256 |
|-----------|---------|
| meta_io | `a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7` |
| telemetry | `6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad` |
| probe | `8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e` |
| test | `8f953392d207eeb46da287128fa8928b69c7de7eec98f8ced44260276eb35206` |
| FAIL report | `b342a83dc233a81f8cc7a1ed13d5bedee0f76b3dff7c38382e860ba900feab2e` |

---

## 8. Verifica installer e dipendenze

| Controllo | Esito |
|-----------|-------|
| O_EXCL + O_NOFOLLOW + O_CLOEXEC | **PASS** (codice) |
| Preflight hash/CRLF/dest free prima di qualsiasi write | **PASS** |
| Forbid path/helper V5.1.2 | **PASS** |
| OUT_DIR v5-1-3 assente richiesto; v5-1-2 tollerato | **PASS** |
| Mode 0600 py / 0700 sh | **PASS** |
| Nessun cleanup su fallimento | **PASS** (documentato; negative tests) |
| `bash -n` probe staging | **PASS** (0) |
| Dipendenza JS `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | presente (preesistente; non modificata) |

Comando installazione unica:

```text
python3 .tmp-v4-build/_install_v5_1_3_exclusive.py
exit: 0
marker: INSTALL_OK
```

---

## 9. Matrice post-installazione

| Controllo | Esito |
|-----------|-------|
| 4 destinazioni presenti, regular, no symlink | **PASS** |
| Mode 0600/0600/0600/0700 | **PASS** |
| SHA = staging validato | **PASS** |
| CRLF assenti | **PASS** |
| `bash -n /tmp/probe_debug_v5_1_3.sh` | **PASS** (0) |
| `/tmp/g2b-mongo-v5-1-3` ancora assente | **PASS** |
| OUT_DIR V5.1.2 fingerprint invariato | **PASS** |
| Helper `/tmp/*v5_1_2*` hash invariati | **PASS** |
| Report FAIL invariato | **PASS** |
| `probe_debug_v5_1_3.sh` **non** invocato | **PASS** |

---

## 10. Stato V5.1.2

Immutabile: codice staging, helper `/tmp`, OUT_DIR evidenza, report FAIL.  
Nessuna cancellazione, rename o overwrite.

---

## 11. Limiti residui e rischi

| Limite | Nota |
|--------|------|
| Probe V5.1.3 non eseguito | richiede auth separata |
| Forma absolute-absence I03 nel file V5.1.2 | resta storicamente conflazionante se lanciata via `main()`; chiusura via runner strutturale G2B-07 |
| Framing mongosh reale | non riesercitato (no probe) |
| Installer non re-eseguibile | DEST_EXISTS atteso (corretto) |

---

## 12. STOP

Nessun probe, nessun mongosh, nessun commit/push, nessun accesso remoto.

PASS G2B-07 = **V5.1.3 installata e verificata localmente**.  
Attendo nuova decisione Founder per eventuale singola esecuzione probe.
