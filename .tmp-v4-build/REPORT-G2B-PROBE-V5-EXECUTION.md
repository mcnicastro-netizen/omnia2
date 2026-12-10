# REPORT — G2-B Probe V5 — Installazione / Esecuzione

Data locale: 2026-12-03  
Autorizzazione: `OMNIA — AUTORIZZAZIONE ESPLICITA — INSTALLAZIONE V5 E UNA SOLA ESECUZIONE PROBE G2-B`

---

## Verdetto complessivo

### STOP — PRECONDITION FAILED

**Nessuna installazione in `/tmp` · nessuna esecuzione della probe · nessun mongosh**

Causa primaria: il wrapper V5 con hash autorizzato **non può** usare la directory dedicata `/tmp/g2b-mongo-v5` senza modificare artefatti (vietato) o indebolire i controlli fail-closed di `meta_io` / telemetria production.  
Inoltre punta in modo fisso a `/tmp/g2b-mongo-v4`, che questo mandato **vieta** di cancellare, sovrascrivere o riutilizzare.

---

## 1. Autorizzazione e perimetro rispettato

| Azione | Stato |
|--------|-------|
| Lettura/ispezione artefatti V5 + dipendenze | eseguita |
| Installazione create-only in `/tmp` | **non eseguita** (STOP pre-install) |
| Esecuzione `probe_debug_v5.sh` | **non eseguita** |
| mongosh / runner / suite / rete / `.env` / Git | **non eseguiti / non acceduti** |
| Modifica sorgenti V5 / archivio preservato / output V4 | **nessuna** |

---

## 2. Hash sorgenti V5

| Artefatto | Atteso | Effettivo | Tipo | Esito |
|-----------|--------|-----------|------|-------|
| `g2b_mongo_ro_load_telemetry_v5.py` | `31a3a914…c2b7` | `31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7` | regular file | **PASS** |
| `probe_debug_v5.sh` | `75b21130…459f` | `75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f` | regular file | **PASS** |
| `test_probe_load_telemetry_v5.py` | `aebecad2…5cf9` | `aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9` | regular file | **PASS** |

Hash installati: **N/A** (installazione non avviata).

---

## 3. Dipendenze e verifiche statiche

### Wrapper (`probe_debug_v5.sh`)

| Voce | Evidenza |
|------|----------|
| Modulo gate load | `TELEMETRY_PY=…/g2b_mongo_ro_load_telemetry_v5.py` — **V5, non fallback gate V4** |
| OUT_DIR hardcoded | `OUT_DIR=/tmp/g2b-mongo-v4` (L15–18, L96–102, L156) |
| Nessun override env | nessun `G2B_OUT_DIR` / variabile di redirezione |
| mongosh | `--nodb --quiet` + `--file` / `load(staged)`; **nessun URI** nello script |
| Gate load | `evaluate … --production` → PASS solo marker stdout scrubbed |
| Persistenza raw | assente (mktemp + cleanup; telemetria solo scrubbed/boolean/bytes) |

### Telemetria V5

| Voce | Evidenza |
|------|----------|
| `PRODUCTION_OUT_DIR` | `"/tmp/g2b-mongo-v4"` |
| `PRODUCTION_META` | `"/tmp/g2b-mongo-v4/probe_debug_meta.txt"` |
| Con `--production` | rifiuta qualsiasi altro OUT_DIR (`OUT_DIR_REJECT`) |
| Gate | `PASS_GATE` solo se `rc==0` ∧ marker in stdout scrubbed; stderr-only → FAIL |

### meta_io V4 (dipendenza effettivamente invocata)

| Voce | Evidenza |
|------|----------|
| `init-dir` | accetta **solo** `/tmp/g2b-mongo-v4` altrimenti `META_DIR_REJECT` |
| `init-meta` / `append` | path meta **solo** `/tmp/g2b-mongo-v4/probe_debug_meta.txt` |
| `stage-dep` | `dst` deve iniziare con `/tmp/g2b-mongo-v4/` |

### Isolamento DB / remoto (statico)

| Controllo | Esito |
|-----------|-------|
| URI / credenziali / `.env` nel wrapper o telemetria V5 | **assenti** |
| Railway / rete / SSH | **non referenziati** |
| mongosh senza `--nodb` | **non presente** nel wrapper |
| Runner / suite / `debug_v4.py` | **non nel grafo** V5 |

→ Nessun STOP per rischio connessione reale **a livello di codice ispezionato**.  
→ STOP per **isolamento output V5 vs V4** (sezione 4 del mandato).

---

## 4. Matrice pre-run

| Controllo | Evidenza richiesta | Esito |
|-----------|-------------------|-------|
| Hash sorgenti V5 | SHA-256 esatti | **PASS** |
| Hash installati | SHA-256 esatti | **FAIL** — installazione non effettuata (blocco precedente) |
| Dipendenze | inventario statico | **PASS** (grafo chiuso; meta_io/scrub/JS V4 necessari ma path-locked a v4) |
| Wrapper | ispezione statica | **PASS** sul gate; **FAIL** su isolamento OUT_DIR V5 |
| Gate V5 | stdout scrubbed obbligatorio | **PASS** (statico) |
| Isolamento database | nessuna connessione reale possibile | **PASS** (statico `--nodb`, no URI) |
| Output V5 `/tmp/g2b-mongo-v5` | dedicata; wrapper deve puntarci | **FAIL** — wrapper+meta_io+telemetry production **hardcoded** a `/tmp/g2b-mongo-v4` |
| Output V4 | non modificare/riutilizzare | **PASS** come vincolo rispettato (nessuna scrittura); **incompatibile** con run del binario attuale |
| Archivio preservato | 12/12 | **non ri-verificato in questo ciclo** (vietato toccarlo; non necessario al STOP) — N/A operativo |
| Sorgenti | nessuna modifica | **PASS** |

**Regola mandato:** anche un solo FAIL obbligatorio → **STOP senza eseguire la probe**.

---

## 5. Directory di output e isolamento

| Path | Ruolo mandato | Stato rispetto al wrapper attuale |
|------|---------------|-----------------------------------|
| `/tmp/g2b-mongo-v5` | OUT_DIR richiesto per V5 | **non supportato** senza modifica sorgenti / nuovi helper |
| `/tmp/g2b-mongo-v4` | evidenze V4 — **fuori perimetro di modifica** | unico OUT_DIR accettato da wrapper+meta_io+`--production` |
| `/tmp/g2b-mongo-v4-preserved` | archivio | non referenziato dal wrapper V5 |

Opzioni scartate (vietate dal mandato):

1. Modificare `probe_debug_v5.sh` / telemetria / meta_io verso `g2b-mongo-v5` → **modifica sorgenti / indebolimento path-lock**.  
2. Installare una copia “patchata” con hash diverso → viola verifica hash installati = baseline.  
3. Eseguire comunque su `/tmp/g2b-mongo-v4` → viola isolamento e conservazione output V4; inoltre `init-dir` fallirebbe se la dir esiste già (`META_DIR_EXISTS`).

---

## 6–9. Esecuzione / telemetria / post-run

| Voce | Valore |
|------|--------|
| Comando unico eseguito | **nessuno** |
| Exit code probe | **N/A** |
| stdout / stderr / marker | **N/A** |
| Classificazione A/B/C/OK | **non applicabile** — telemetria runtime non prodotta |
| Post-run | **non applicabile** |

Differenza vs intento operativo: l’incertezza runtime su `load()` **non** è chiusa in questo ciclo; è chiusa invece l’idoneità del binario V5 *attuale* (hash `75b21130…`) a rispettare il contratto di isolamento `/tmp/g2b-mongo-v5` senza nuova implementazione autorizzata.

---

## 10. Matrice conclusiva

| Area | Evidenza | Verdetto |
|------|----------|----------|
| Installazione V5 | non avviata per precondizione | **FAIL** (bloccata) |
| Pre-run | OUT_DIR V5 non impostabile in sicurezza | **FAIL** |
| Singola probe | non eseguita | **N/A** |
| Telemetria runtime | assente | **N/A** |
| Classificazione | — | **N/A** |
| Output | nessuna scrittura | **PASS** (non alterato) |
| Archivio preservato | non toccato | **PASS** (non modificato; 12/12 non ri-hashato qui) |
| Perimetro | nessuna operazione vietata | **PASS** |

---

## 11. Anomalie / limiti / non verificabile

- **Blocker preciso:** path-lock triplo (`probe_debug_v5.sh` + `PRODUCTION_*` telemetria + `meta_io` V4) su `/tmp/g2b-mongo-v4`, incompatibile con mandato OUT_DIR=`/tmp/g2b-mongo-v5` e col divieto di riuso/modifica output V4.
- **Correzione minima (richiede nuova auth di implementazione, non eseguita):** variante V5.1 con OUT_DIR/META allowlist su `/tmp/g2b-mongo-v5`, meta_io compatibile create-only su quel path, telemetria `--production` allineata; nuovi hash; test isolati; poi install create-only + una run.
- Suite V5 30/30: evidenza Founder precedente — **non ripetuta**.
- Runtime `load()` marker: **ancora non osservato** in V5 operativa.

---

### STOP — PRECONDITION FAILED
