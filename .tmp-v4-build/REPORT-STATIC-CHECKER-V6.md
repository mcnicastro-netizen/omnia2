# REPORT — Static Checker V6

Data locale: 2026-12-03  
Ambito: `.tmp-v4-build` — sola preparazione locale del checker  
Nessuna esecuzione di install/probe/runner/suite/Mongo/Railway

---

## A. Verdetto

**PASS CON LIMITAZIONI — idoneo per la successiva fase di verifica locale controllata (non ancora runtime).**

- Test avversari V6: **26/26 PASS** (exit 0)
- Checker V6 su helper V4: **CRIT_PASS=14 CRIT_FAIL=0 CRIT_UNVERIFIED=0 EXIT=0**
- Falsi PASS critici noti V5 (secondo `os.open` / riuso nome FD): **eliminati** (T06/T07)
- Runtime filesystem / mongosh / Production: **non verificati** (INFO)

Il checker V6 è un verificatore **statico conservativo** utilizzabile per decidere l’avanzamento alla successiva autorizzazione locale. **Non** autorizza installazione, probe o G2-B Production.

---

## B. Integrità

### B.1 V4 / V5 invariati (byte-per-byte)

| File | SHA-256 |
|------|---------|
| `install_lf.py` | `8672952bdbdacdc30cca5240ac76c81089b19d42f9c0a26808b13452b3635743` |
| `probe_debug.sh` | `42424fc21ec861b852b91c1fbcbef6e56aa4ae0f509f3c960476c27216af8263` |
| `g2b_mongo_ro_scrub_v4.py` | `cab6ea94702b14b37d4a1261e22b078b66c61311c24625fb07ea35c1a176f5f3` |
| `g2b_mongo_ro_stdin_probe_v4.js` | `673feb106cc43c7f59adf161638351499820f41bb56989a7af53c1fce51e3513` |
| `g2b_mongo_ro_meta_io_v4.py` | `4e77e74b19e135c03a0dd16d14831b56d4d62306c081142b992a2cdb4d809f3a` |
| `static_check_helpers_v4.py` | `e831880a5616a508d0b234c876b5a5eb966891e6c4fb8a1dba37e85749dc89fa` |
| `static_check_helpers_v5.py` | `8c31a4cef9a16bf0bd793360da90273ab5a9500e49c9dc80f5169ccb0421513d` |
| `test_static_check_helpers_v5.py` | `6f22ec118a77c4257a19ec60509f102924608b0da77e976ba0f296f4e8830f71` |

### B.2 Nuovi artefatti V6

| File | SHA-256 | Byte | Righe | Timestamp |
|------|---------|------|-------|-----------|
| `static_check_helpers_v6.py` | `2646364b0ba1e642a9146f33d29b901de09b383bb4e4c266d98c71acfa5a7c99` | 47760 | 1277 | 2026-12-03 13:40:36 +0100 |
| `test_static_check_helpers_v6.py` | `7ffde62dae17402c37a4daca3f651d52a3cf283d84f18af1eb55e10a32ae016b` | 13236 | 418 | 2026-12-03 13:38:49 +0100 |
| `REPORT-STATIC-CHECKER-V6.md` | (questo file) | — | — | — |

---

## C. Matrice requisiti P0

| ID | Proprietà | Implementazione | Test | Risultato | Limiti |
|----|-----------|-----------------|------|-----------|--------|
| P0-A | OpenSite univoco; no eredità su reopen | `OpenRec.oid` + rebind variabile | T06, T07 | **PASS** | Alias FD → UNVERIFIED (non tracking SSA completo) |
| P0-B | Ordine open→ops→close | timeline `ops` + close-before-IO | T08 | **PASS** | Non CFG completo di tutti i path interleavati |
| P0-C | must vs conditional | `must=False` in if opachi; return tronca | T09,T11–T14 | **PASS** | Analisi path semplificata, non model checker |
| P0-D | Cleanup associato | `CLOSE_FINALLY` vs `CLOSE`; wrong fd | T09,T10,T14 | **PASS** | Runtime close success non dimostrato |
| P0-E | Forme non supportate → UNVERIFIED | alias open/FD, helper | T15–T17 | **PASS** | Supporto keyword `flags=` presente (T18) |
| P0-F | ELOOP Attribute + getattr | `note_error_handling` | T19,T20 + controllo critico install | **PASS** | — |

Exit code: 0 / 1 / 2 come da mandato (T21, T22).

---

## D. Matrice test avversari

| ID | Caso | Atteso | Ottenuto | Esito |
|----|------|--------|----------|-------|
| T01 | FD corretto | PASS | PASS | PASS |
| T02 | fstat altro FD | FAIL | FAIL | PASS |
| T03 | read altro FD | FAIL | FAIL | PASS |
| T04 | write_all altro FD | FAIL | FAIL | PASS |
| T05 | fsync altro FD | FAIL | FAIL | PASS |
| T06 | secondo os.open stesso nome | FAIL/UNVERIFIED (mai PASS) | FAIL/UNVERIFIED | PASS |
| T07 | riassegnazione FD | FAIL/UNVERIFIED | FAIL/UNVERIFIED | PASS |
| T08 | close prima I/O | FAIL | FAIL | PASS |
| T09 | close condizionale | FAIL/UNVERIFIED | FAIL/UNVERIFIED | PASS |
| T10 | close FD sbagliato | FAIL | FAIL | PASS |
| T11 | fsync solo ramo | FAIL/UNVERIFIED | FAIL/UNVERIFIED | PASS |
| T12 | fstat solo ramo | FAIL/UNVERIFIED | FAIL/UNVERIFIED | PASS |
| T13 | return anticipato | FAIL/UNVERIFIED | FAIL/UNVERIFIED | PASS |
| T14 | cleanup non dimostrabile | FAIL/UNVERIFIED | FAIL/UNVERIFIED | PASS |
| T15 | alias os.open | UNVERIFIED | UNVERIFIED | PASS |
| T16 | alias FD | UNVERIFIED | UNVERIFIED | PASS |
| T17 | helper open | UNVERIFIED | UNVERIFIED | PASS |
| T18 | flags= keyword | PASS o UNVERIFIED | PASS | PASS |
| T19 | getattr ELOOP | riconosciuto | sì | PASS |
| T20 | ELOOP assente | non riconosciuto | sì | PASS |
| T21 | solo UNVERIFIED critici | exit 2 | 2 | PASS |
| T22 | tutti critici PASS | exit 0 | 0 | PASS |
| T23 | nested omonima | FAIL | FAIL | PASS |
| T24 | if False | FAIL | FAIL | PASS |
| T25 | overwrite flag | FAIL | FAIL | PASS |
| T26 | hasattr classification | HASATTR_GUARDED | HASATTR_GUARDED | PASS |

**SUMMARY test: PASS=26 FAIL=0 TOTAL=26 — exit 0**

---

## E. Risultato checker V6 sugli helper V4

```
SUMMARY PASS=30 FAIL=0 UNVERIFIED=0 INFO=7
CRIT_PASS=14 CRIT_FAIL=0 CRIT_UNVERIFIED=0 EXIT=0
```

Controlli critici tutti PASS, tra cui:

- `install_read_source_secure` (oid=1, fstat+read+close_finally)
- `install_read_open_nofollow` (hasattr-guarded, con INFO soft-degrade)
- `install_open_excl_nofollow` + `install_open_excl_eloop_handling` (ELOOP via getattr)
- `meta_append` / `meta_init_meta` / `meta_stage_dep` (src_oid≠dst_oid)
- probe: no bash meta write, staged paths, meta_io sequence

INFO (non PASS): fallback O_NOFOLLOW, limiti shell, runtime FS, mongosh, secrets, Production HOLD.

---

## F. Limiti residui

### Blocker per fase successiva (install/probe)
**Nessun blocker statico critico residuo** sul set V4 analizzato (EXIT=0, CRIT_UNVERIFIED=0).

### Limiti statici accettabili
- Non è un analizzatore Python universale / CFG completo
- Alias FD espliciti → UNVERIFIED (fail-closed)
- Soft-degrade `hasattr(O_NOFOLLOW)` documentato INFO, non equivalenza Linux hard
- Probe shell: controlli testuali strutturati

### Solo runtime
- Race FS effettive, semantica kernel O_EXCL/O_NOFOLLOW
- Crash Phase3 parziale (`NOTE_PARTIAL_WRITE_RISK`)
- Comportamento mongosh live
- Assenza universale segreti
- Autorizzazione Production

---

## G. Decisione operativa

1. **V6 ha eliminato i falsi PASS critici noti?** **Sì** (T06/T07/T08 + OpenSite identity).
2. **Esistono ancora controlli critici UNVERIFIED?** **No** sulla run V4 (CRIT_UNVERIFIED=0).
3. **Gli helper V4 superano i controlli statici richiesti?** **Sì**, secondo V6 EXIT=0.
4. **Blocker concreto ancora aperto?** **Nessuno statico**; il blocker successivo è **autorizzativo/runtime**: esecuzione controllata (prima solo install_lf, poi probe) **non ancora autorizzata**.
5. **Prossimo step verso prova dal vivo pre-GTM?** Review Founder di questo report → **autorizzazione separata e circoscritta** a `install_lf.py` (sola installazione LF locale allowlist), con verifica hash post-install; **poi** auth separata per `probe_debug.sh`. Nessun passaggio automatico.

---

## H. Comandi eseguiti

```text
wsl python3 .../test_static_check_helpers_v6.py   → exit 0
wsl python3 .../static_check_helpers_v6.py        → exit 0
wsl sha256sum / wc / ls (integrità)               → exit 0
```

**Non eseguiti:** install_lf, probe_debug, meta_io, runner, suite, mongosh, Railway, Mongo, Git.

**Non modificati:** helper V4, checker/test V5.

---

## STOP

Nessuna fase operativa successiva eseguita o proposta come automatica.
