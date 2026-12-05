# REPORT — G2-B V5.1 Diagnosi post-STOP (sola lettura)

Data locale: 2026-12-03  
Mandato: diagnosi read-only — **nessuna conversione, correzione, reinstall, probe, mongosh**

Sintomo osservato (Founder):
```text
: invalid option name.sh: line 5: set: pipefail
PROBE_EXIT:2
```

---

## Verdetto

### STOP — CAUSA DIMOSTRATA (CRLF nel binario V5.1 approvato)

**Decisione operativa:** **STOP / NO-GO** per riesecuzione con lo stesso artefatto.  
Serve remediation separata (nuova versione LF + hash nuovi + test/preflight), **non** applicata in questo ciclo.

---

## 1. Ambiente shell

| Voce | Evidenza |
|------|----------|
| `$SHELL` | `/bin/bash` |
| `bash` | GNU bash **5.1.16(1)-release** (x86_64-pc-linux-gnu) |
| `/bin/sh` | symlink → **dash** |
| `/bin/bash` | binario bash reale |

`pipefail` è supportato da Bash 5.1. **Non** è un problema di versione Bash.

Nota: se lo script fosse invocato come `sh script` (dash), `set -o pipefail` fallirebbe diversamente; qui l’errore tipico con **CRLF** su `set -Eeuo pipefail` è `set: pipefail: invalid option name` perché l’opzione letta è `pipefail\r`.

---

## 2. File eseguito — identità e hash

| Percorso | Tipo | Mode | Symlink | SHA-256 |
|----------|------|------|---------|---------|
| `/tmp/probe_debug_v5_1.sh` | regular file | `700` | no | `afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a` |
| `.tmp-v4-build/probe_debug_v5_1.sh` (sorgente) | regular | — | — | `afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a` |

| Controllo | Esito |
|-----------|-------|
| Hash = baseline V5.1 approvato `afac079c…b06a` | **MATCH** |
| `cmp` installato vs staging | **identici** (`cmp_exit:0`) |
| Modifica durante/dopo install | **non rilevata** (byte-identico al preflight) |

`file`:
```text
Bourne-Again shell script, Unicode text, UTF-8 text executable, with CRLF line terminators
```

---

## 3. Byte e riga 5 (causa)

Shebang e inizio file (`od`):
```text
23 21 2f 75 73 72 2f 62 69 6e 2f 65 6e 76 20 62 61 73 68 0d 0a
#  !  /  u  s  r  /  b  i  n  /  e  n  v     b  a  s  h  \r \n
```

Riga 5 (contenuto logico `set -Eeuo pipefail`) termina con **`0d 0a` (`\r\n`)**:
```text
73 65 74 20 2d 45 65 75 6f 20 70 69 70 65 66 61 69 6c 0d 0a
s  e  t     -  E  e  u  o     p  i  p  e  f  a  i  l  \r \n
```

**Meccanismo dimostrato:** Bash interpreta l’argomento di `set` come l’opzione `pipefail\r` (nome non valido) → exit **2**, errore di shell **prima** di qualsiasi logica probe.

`bash -n /tmp/probe_debug_v5_1.sh` in questo ambiente conferma l’incompatibilità sintattica legata a CRLF (coerente con l’installer shell `_install_v5_1.sh` già fallito su `bash -n` per lo stesso motivo di famiglia CRLF).

---

## 4. Artefatti del tentativo

| Percorso | Stato |
|----------|-------|
| `/tmp/g2b-mongo-v5` | **assente** (`OUT_EXISTS=no`) |
| Contenuti OUT_DIR / meta / scrub staged | **nessuno creato** |
| Archivio preservato / V4 OUT_DIR | **non toccati** da questo fallimento precoce |

Il tentativo **non** ha raggiunto mongosh, stage-dep, telemetria load, né scrittura operativa sotto OUT_DIR.

---

## 5. Impatto sul perimetro autorizzato

| Voce | Impatto |
|------|---------|
| Integrità hash V5.1 | Conservata: il file “rotto” **è** l’artefatto approvato (CRLF incluso nell’hash) |
| Staging-bound install | Non ha alterato i byte |
| Evidenza runtime load/marker | **Non ottenuta** (STOP pre-gate) |
| Violazione V4 / preserved / rete | **Nessuna** osservata |

---

## 6. Causa — classificazione

| Ipotesi | Verdetto |
|---------|----------|
| Bash troppo vecchio / senza pipefail | **ESCLUSA** (5.1.16) |
| Script diverso dall’hash approvato | **ESCLUSA** (MATCH + cmp) |
| Installazione ha corrotto il file | **ESCLUSA** (identico allo staging) |
| Interpretazione da dash come `/bin/sh` senza bash | **NON necessaria** a spiegare il sintomo; shebang/env bash + errore tipico CRLF |
| **CRLF (`\r`) su `set -Eeuo pipefail`** | **CAUSA DIMOSTRATA** |

---

## 7. Remediation proposta (NON applicata)

1. Produrre **V5.1.1** (o patch autorizzata) con **LF-only** su wrapper (+ verificare meta/telemetry/test per CRLF).  
2. Nuovi SHA-256; suite isolata; preflight; **nuova** auth install+probe.  
3. Gate pre-install: `file` deve **non** riportare `CRLF`; `bash -n` PASS obbligatorio.  
4. **Non** “dos2unix” sull’artefatto hash-locked attuale senza nuova versione/hash.

---

## 8. Decisione

| Domanda | Risposta |
|---------|----------|
| Rieseguire lo stesso `/tmp/probe_debug_v5_1.sh`? | **NO-GO** |
| Conversione/reinstall ora? | **VIETATO** da questo mandato |
| Probe runtime conclusiva? | **NON ottenuta** |

### STOP — CAUSA DIMOSTRATA — REMEDIATION RICHIESTA (NON APPLICATA)
