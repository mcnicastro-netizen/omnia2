# REPORT — G2-B V5.1.4 Installation and Postcheck (STEP G2B-11)

Data: 2026-12-04  
Autorizzazione: **STEP G2B-11**  
Probe / mongosh: **NON eseguiti**

---

## 1. Verdetto complessivo

### PASS

| Significato | Non significa |
|-------------|---------------|
| V5.1.4 installata e verificata in `/tmp` | Probe runtime PASS |
| Hash staging ≡ installati | G2-B concluso |

---

## 2. Checkpoint iniziale

| Controllo | Esito |
|-----------|-------|
| Hash artefatti V5.1.4 / JS / installer / PRE-G2B10 | **PASS** (match G2B-10) |
| FAIL V5.1.2 / V5.1.3 immutati | **PASS** |
| Destinazioni `/tmp` V5.1.4 assenti pre-install | **PASS** |
| OUT_DIR `/tmp/g2b-mongo-v5-1-4` assente | **PASS** |
| OUT_DIR V5.1.2 / V5.1.3 presenti | **PASS** |

---

## 3. Revisione installer

File: `_install_v5_1_4_exclusive.py`  
SHA-256: `0b13ac401cfe2f6ad10eb8762648aad1328f966569589311dcf4a15ed3dd9875` (= preflight)

| Requisito | Esito |
|-----------|-------|
| O_EXCL + O_NOFOLLOW + O_CLOEXEC | **PASS** |
| Path-lock OUT `/tmp/g2b-mongo-v5-1-4` | **PASS** |
| Forbid V5.1.2 / V5.1.3 | **PASS** |
| STOP su dest esistenti | **PASS** |
| Nessun cleanup/rm | **PASS** |
| Hash pin + mode 0600/0700 | **PASS** |
| Differenze vs preflight | **nessuna** |

---

## 4. Installazione

```text
comando: python3 .tmp-v4-build/_install_v5_1_4_exclusive.py
esito: INSTALL_OK
exit: 0
retry: 0
```

---

## 5. Matrice staging ↔ installato

| Destinazione | Mode | SHA-256 | Match |
|--------------|------|---------|-------|
| `/tmp/g2b_mongo_ro_scrub_v5_1_4.py` | 0600 | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | YES |
| `/tmp/g2b_mongo_ro_meta_io_v5_1_4.py` | 0600 | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | YES |
| `/tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py` | 0600 | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | YES |
| `/tmp/probe_debug_v5_1_4.sh` | 0700 | `60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3` | YES |
| `/tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js` | 0600 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | YES |

---

## 6. Postcheck

```text
PASS OUT_DIR still absent (correct)
PASS /tmp/g2b_mongo_ro_scrub_v5_1_4.py mode=0o600 sha=ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced
PASS /tmp/g2b_mongo_ro_meta_io_v5_1_4.py mode=0o600 sha=dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f
PASS /tmp/g2b_mongo_ro_load_telemetry_v5_1_4.py mode=0o600 sha=4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f
PASS /tmp/probe_debug_v5_1_4.sh mode=0o700 sha=60b89bbc03373d10d949e24f69c4e250b19220817ea0cad178ebb922881c6bd3
PASS /tmp/g2b_mongo_ro_stdin_probe_v5_1_4.js mode=0o600 sha=2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d
PASS bash -n installed probe rc=0
PASS probe dependency coherence
PASS hist /tmp/g2b_mongo_ro_scrub_v5_1_3.py
PASS hist /tmp/probe_debug_v5_1_3.sh
PASS hist /tmp/g2b_mongo_ro_meta_io_v5_1_2.py
PASS hist /tmp/probe_debug_v5_1_2.sh
PASS hist /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-2-SINGLE-PROBE-EXECUTION.md
PASS hist /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/REPORT-G2B-V5-1-3-SINGLE-PROBE-EXECUTION.md
PASS hist /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/g2b_mongo_ro_scrub_v5_1_4.PRE-G2B10.py
PASS hist /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_install_v5_1_4_exclusive.py
PASS hist OUT /tmp/g2b-mongo-v5-1-2
PASS hist OUT /tmp/g2b-mongo-v5-1-3
```

---

## 7. Matrice requisito / evidenza / verdetto

| Requisito | Evidenza | Verdetto |
|-----------|----------|----------|
| Installer verificato | §3 | **PASS** |
| Install una volta | §4 | **PASS** |
| Hash match | §5 | **PASS** |
| Regular / no symlink / mode / LF / bash -n | §6 | **PASS** |
| Storici immutati | HIST hashes | **PASS** |
| Nessun probe | — | **PASS** |

---

## 8. Limiti residui

| Limite | Nota |
|--------|------|
| Probe V5.1.4 non eseguito | richiede G2B-12 / auth separata |
| Framing runtime ancora non dimostrato | residuo noto |

---

## 9. STOP

Verdetto: **PASS**

PASS = V5.1.4 installata e verificata localmente. Attendo decisione Founder per il singolo probe.
