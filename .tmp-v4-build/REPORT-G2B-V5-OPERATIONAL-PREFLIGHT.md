# REPORT — G2-B V5 Operational Preflight

Data locale: 2026-12-03  
Ambito: preflight **statico** V5 + evidenza suite isolata già eseguita dal Founder  
**Nessuna installazione in `/tmp` · nessun probe · nessun mongosh · nessun runner/suite**

---

## A. Verdetto complessivo

### PASS

La V5 in staging è integra, collegata correttamente, fail-closed sul gate load, e pronta per una **autorizzazione separata** di installazione + singola esecuzione locale.

---

## B. Integrità artefatti V5

Percorso base: `.tmp-v4-build/`  
Verifica eseguita in questo preflight (hash + tipo file).

| File | Hash atteso | Hash effettivo | Regolare / non symlink | Verdetto |
|------|-------------|----------------|------------------------|----------|
| `g2b_mongo_ro_load_telemetry_v5.py` | `31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7` | `31a3a914100895b160eb2c1ae0db0ace2c2d30abd2fefd9d8a643a69a7a5c2b7` | regular file | **MATCH** |
| `probe_debug_v5.sh` | `75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f` | `75b2113086c7e05d47da2a07e699ba3df50f4424490cdec678dc0e35bdf2459f` | regular file | **MATCH** |
| `test_probe_load_telemetry_v5.py` | `aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9` | `aebecad2c58e86aee21b301bb2e1cc58435bcb1038d05d8916b561d803745cf9` | regular file | **MATCH** |

Nessun conflitto hash. Nessuna modifica effettuata.

---

## C. Matrice flusso

Flusso ricostruito da `probe_debug_v5.sh` + `g2b_mongo_ro_load_telemetry_v5.py` (sola lettura).

| # | Sorgente | Funzione / operazione | Comportamento | Destinazione scrittura | Controllo | Evidenza statica | Verdetto |
|---|----------|----------------------|---------------|------------------------|-----------|------------------|----------|
| 1 | `probe_debug_v5.sh` | path constants | `TELEMETRY_PY` → modulo V5 staging; helper V4 solo meta/scrub/JS | nessuna | no fallback silenzioso del gate load a V4 | L14 `TELEMETRY_PY=…/g2b_mongo_ro_load_telemetry_v5.py` | **PASS** |
| 2 | wrapper | `require_file` / symlink refuse | STOP se manca o è symlink | — | dep presenti, non symlink | L88–94 | **PASS** |
| 3 | wrapper | `meta_io init-dir/init-meta/stage-dep` | create-only via meta_io V4 | solo `/tmp/g2b-mongo-v4` (+ staged) | fail-closed se dir esiste | L96–102; meta_io `META_DIR_EXISTS` | **PASS** (contratto) |
| 4 | wrapper | `mongosh --version` | check locale binario | meta `mongosh_version=*` | die se fail | L106–111 | previsto solo in run futura |
| 5 | wrapper | Invocazione 1 `--file` | cattura stdout/stderr → scrub → marker stdout | mktemp; meta file_* | FAIL se rc≠0 o no marker | L118–135 | previsto run futura |
| 6 | wrapper | Invocazione 2 `printf load\|mongosh` | cattura raw in mktemp | mktemp only | `set +e` cattura rc | L142–146 | previsto run futura |
| 7 | wrapper → Python V5 | `python3 "$TELEMETRY_PY" evaluate … --production` | acquisisce raw via O_NOFOLLOW; scrub; telemetria; gate | meta + `load_*.scrub` sotto OUT_DIR | `tele_rc` propagato | L151–164 | **PASS** |
| 8 | `cmd_evaluate` | `read_regular_file` | acquire fail → `STOP:*` exit 1 | — | no raw persist | L437–442 | **PASS** |
| 9 | `evaluate_load_streams` | scrub_fn ×2 | scrub fail → TelemetryError → STOP | — | fail-closed | L345–352, L461–463 | **PASS** |
| 10 | `evaluate_load_streams` | classificazione A/B/C/OK | boolean raw vs scrubbed + byte counts | meta lines allowlist | no grezzi in meta | L356–361, telemetry_lines | **PASS** |
| 11 | `evaluate_load_streams` | gate ufficiale | PASS solo `rc==0` ∧ marker stdout scrubbed; stderr-only → FAIL | — | L363–368 | **PASS** |
| 12 | `persist_scrubbed_file` | O_EXCL\|NOFOLLOW\|0600 | solo nomi allowlist; no overwrite/symlink/traversal | `OUT_DIR/load_{stdout,stderr}.scrub` | TelemetryError | L252–296 area persist | **PASS** |
| 13 | `emit_probe_messages` | stdout allowlist | `PROBE_LOAD_OK` / `FAIL:*` / `STOP:*`; exit 0 solo PASS_GATE | stdout processo | L418–432 | **PASS** |
| 14 | wrapper | post-evaluate | stampa `tele_out`; se `tele_rc≠0` → `exit 1`; altrimenti `PROBE_DEBUG_PASS` | meta `verdict=PASS` solo se tele OK | L161–168 | **PASS** |
| 15 | wrapper | `cleanup` trap | `rm -f` **solo** i 4 mktemp | mktemp vars | `\|\| true` solo qui (non su gate) | L25–28 | **PASS** (non critico) |

**Dipendenze V4 usate dal wrapper (esplicite, non fallback del gate load):**  
`/tmp/g2b_mongo_ro_meta_io_v4.py`, `…_scrub_v4.py`, `…_stdin_probe_v4.js` — necessarie alla futura run; il **gate load** è esclusivamente V5.

---

## D. Matrice sicurezza

| Area | Esito | Evidenza |
|------|-------|----------|
| Gate stdout | **PASS** | `PASS_GATE` solo se marker in scrubbed stdout |
| stderr | **PASS** | marker solo stderr → `FAIL_LOAD_MARKER` (mai PASS) |
| Scrubber | **PASS** | errori → STOP; persist solo scrubbed |
| Telemetria | **PASS** | linee allowlist; write fail → STOP; no upgrade a PASS |
| Filesystem | **PASS** | production lock OUT_DIR/META; O_EXCL; no traversal; no overwrite |
| Cleanup | **PASS** | solo mktemp del probe; non tocca OUT_DIR/preservati |
| Subprocess (modulo V5) | **PASS** | nessuno `subprocess`/`os.system`; solo stdlib + import scrubber path |
| Rete / database | **PASS** (statico) | nessun import rete/DB nel modulo V5 |
| Segreti / `.env` | **PASS** (statico) | nessuna lettura `.env`; no dump grezzi |
| Invocazioni indirette | **Distinte** | vedi sotto |

### Invocazioni raggiungibili — classificazione

| Target | Nel preflight attuale | Nella futura esecuzione autorizzata | Note |
|--------|----------------------|-------------------------------------|------|
| Modulo V5 `evaluate` | raggiungibile dal wrapper (non eseguito ora) | sì | gate load |
| `python3` + scrub V4 staged | via wrapper / evaluator | sì | locale |
| `mongosh --nodb` / `load()` / `--file` | **nel wrapper, non eseguito in preflight** | solo se Founder autorizza probe | `--nodb`; no URI nello script |
| meta_io V4 | nel wrapper | sì | path fissi OUT_DIR |
| runner / suite / `debug_v4.py` | **non referenziati** da V5 | no | assenti dal grafo |
| Railway / rete / SSH / Git | **non referenziati** | no | — |

Nessun percorso indiretto V5 avvia runner/suite/remoto in questa modalità.

---

## E. Test (evidenza Founder — non ripetuti)

Comando eseguito dal Founder in Ubuntu WSL:

```text
python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/test_probe_load_telemetry_v5.py
```

Output finale riportato:

```text
Ran 30 tests in 1.009s

OK
```

| Voce | Valore |
|------|--------|
| Test eseguiti | 30 |
| Superati | 30 |
| Falliti | 0 |
| mongosh | nessuna esecuzione (dichiarazione Founder + design suite) |
| probe / runner / suite G2-B | non eseguiti |
| Exit code shell separato | **non registrato** — non dichiarato; evidenza = unittest **OK** |

### Matrice test-evidenza-verdetto (sintesi copertura)

| ID | Scenario | Atteso | Evidenza | Verdetto |
|----|----------|--------|----------|----------|
| T01 | Marker solo stdout | PASS_GATE | suite OK | **PASS** |
| T02 | Marker solo stderr | FAIL/STOP | suite OK | **PASS** |
| T03 | Assente entrambi | FAIL | suite OK | **PASS** |
| T04 | rc=0 no marker | FAIL | suite OK | **PASS** |
| T05 | rc≠0 con marker | FAIL_RC | suite OK | **PASS** |
| T06 | Stream vuoti | FAIL | suite OK | **PASS** |
| T07 | Marker alterato | FAIL | suite OK | **PASS** |
| T08 | Scrub elimina marker (B) | FAIL class B | suite OK | **PASS** |
| T09–T12 | Acquire/scrub errors | STOP | suite OK | **PASS** |
| T13–T14 | Duplicati / CRLF | deterministico | suite OK | **PASS** |
| T15 | Secret artificiali | no leak | suite OK | **PASS** |
| T16–T20 | Meta/FS fail-closed | STOP / no overwrite | suite OK | **PASS** |
| T21–T24 | C / noise / byte counts | FAIL o PASS coerenti | suite OK | **PASS** |
| ADV×6 | no PASS su errore; no raw; no escape; A/B/C | OK | suite OK | **PASS** |

---

## F. Limiti residui / precondizioni per auth successiva

Da verificare **solo** sotto nuova autorizzazione Founder (non eseguite ora):

1. **Installazione V5** (se richiesta): hash pre/post; create-only; permessi restrittivi; STOP su conflitto; nessun overwrite di V4/preservati.  
   Oggi `TELEMETRY_PY` punta allo staging `.tmp-v4-build` (intenzionale).
2. **OUT_DIR `/tmp/g2b-mongo-v4`**: deve soddisfare il contratto `init-dir` create-only (assente, o cleanup autorizzato separato). Non verificato/modificato in questo preflight.
3. **Integrità helper V4 in `/tmp`** e archivio preservato: da ri-hashare immediatamente prima della run operativa.  
   Evidenza **riportata** (non ripetuta qui): report implementazione V5 — V4/preservati/output STOP invariati al momento dell’implementazione.
4. **Singola esecuzione** di `probe_debug_v5.sh` (o path installato equivalente): unica run; no retry; no runner/suite; no rete/Railway/Mongo dati.

---

## G. Stato autorizzativo (questo ciclo)

- Installazione V5 in `/tmp`: **non eseguita**
- `probe_debug_v5.sh` / probe V4: **non eseguiti**
- mongosh / `load()` / `--file`: **non eseguiti**
- runner / suite G2-B: **non eseguiti**
- Accesso remoto / Railway / MongoDB dati / SSH / `.env`: **nessuno**
- Modifiche a `/tmp`, V4, preservati, output STOP: **nessuna**
- Suite isolata: **non ripetuta** (evidenza Founder 30/30 OK)

---

### V5 PREFLIGHT PASS — READY FOR SEPARATE INSTALL AND PROBE AUTHORIZATION
