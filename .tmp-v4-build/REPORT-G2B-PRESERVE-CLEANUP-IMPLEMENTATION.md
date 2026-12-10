# REPORT — G2-B Preserve + Cleanup Implementation V1

Data locale: 2026-12-03  
Auth: `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE` (solo implementazione + test isolati)  
**Non eseguito** su percorsi reali: nessuno `--plan/--preserve/--cleanup` contro `/tmp/g2b-mongo-v4`

---

## Verdetto

### IMPLEMENTATION AND ISOLATED TESTS PASS — READY FOR OPERATIONAL AUTHORIZATION

- Test isolati: **24/24 PASS**, exit `0`
- Directory reale `/tmp/g2b-mongo-v4`: **non modificata** (T24 snapshot before/after)
- Destinazione reale `/tmp/g2b-mongo-v4-preserved`: **assente** (nessuna preservazione reale)
- Nessun P0/P1 aperto sull’implementazione testata

---

## Manifest (riconciliata con inventario)

Fonte: `REPORT-G2B-EXISTING-DIR-INVENTORY.md` — 12 file, hash e size esatti.

| Nome | Size | SHA-256 |
|------|------|---------|
| `baseline_after.txt` | 1585 | `69a0e708c549957e82f701aa553ab5ebd9ce926a50f3b33794e94144b00e1a8f` |
| `baseline_before.txt` | 1585 | `69a0e708c549957e82f701aa553ab5ebd9ce926a50f3b33794e94144b00e1a8f` |
| `last_probe_meta.txt` | 15 | `7330f5332eac627899355c7fefccb3ed49e02096025db0a0a0dbea155036d301` |
| `log_stderr.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `log_stdout.txt` | 77 | `63b961d5eed93c705f5179b8e90acf8a932ad8b00dfc0f928ef3066f8da03fdb` |
| `runner.log` | 77 | `63b961d5eed93c705f5179b8e90acf8a932ad8b00dfc0f928ef3066f8da03fdb` |
| `sample_bad_agg.js` | 147 | `0598c8cdf68a61feee375a67c638042c82519432326275bd22fb5da099d99516` |
| `scrub_selftest.txt` | 202 | `9bd203f7a3c4d0e135459300680efa202f2a5c08efde408dc7763bf7298b75ba` |
| `scrub_unit.out` | 186 | `a6c9fee33e3d7a7a6bc9a377e97c71e4b9c72a2faa17e7d92e8152c487e04b86` |
| `suite_results.tsv` | 2960 | `3b179054a22ceda68281303d5bf02c8f29a7710b82fcd54d6296168043dcee7a` |
| `suite_summary.txt` | 15 | `af0095218cd85c276f6c910b772cb6c2ae8a1476aacef5220db819d73b43ed6f` |
| `suite_transcript.txt` | 18716 | `10fdb223e9529873ac794a13a6bbcc47d4947d700a91e12850879a3b58b0031f` |

Costanti operative CLI:

- `SRC_PATH = /tmp/g2b-mongo-v4`
- `DST_PATH = /tmp/g2b-mongo-v4-preserved`

---

## Hash nuovi deliverable

| File | SHA-256 | Byte | Righe |
|------|---------|------|-------|
| `preserve_cleanup_g2b_v1.py` | `ec1a065f2f0fc96ecfddf7ec696dd750177b820cf783b1a63b79a58038fa507e` | 16051 | 438 |
| `test_preserve_cleanup_g2b_v1.py` | `eab357473070a65dc8646783c09c622c3d5e8a470d4bc7728b179462f2aae7b2` | 16762 | 399 |

---

## Architettura e controlli

| Area | Comportamento |
|------|----------------|
| Path CLI | Fissi; nessun argomento path utente |
| Preservazione | Verifica listing ≡ manifest; read `O_RDONLY\|O_NOFOLLOW`; mkdir dst esclusivo `0700`; write `O_CREAT\|O_EXCL\|O_NOFOLLOW` `0600`; verify hash dst; fail → originali intatti |
| Cleanup | Richiede `--i-confirm-cleanup`; verifica dst e src vs manifest; unlink **per nome** (no wildcard/`rm -rf`); `rmdir` solo se vuota; **mai** cancella dst |
| Fail-closed | EXTRA/MISSING/HASH/SYMLINK/SPECIAL/DST_EXISTS → stop dedicato |
| Exit code | 0 PASS; 1 integrità; 2 conflitto path; 3 FS; 4 interrupt; 5 precondizione; 6 usage |

Modalità: `--plan` | `--preserve` | `--cleanup` | `--preserve-and-cleanup` (mutuamente esclusive).

---

## Matrice test (isolati)

| ID | Caso | Esito |
|----|------|-------|
| T01 | preserve 12 file synth | PASS |
| T02 | hash src/dst | PASS |
| T03 | dst esiste | PASS |
| T04 | src assente | PASS |
| T05 | file extra | PASS |
| T06 | file mancante | PASS |
| T07 | hash alterato | PASS |
| T08 | symlink | PASS |
| T09 | fifo speciale | PASS |
| T10 | dst inattesa (file) | PASS |
| T11 | errore mkdir/copia | PASS |
| T12 | post-copy originali intatti | PASS |
| T13 | cleanup senza preserve | PASS |
| T14 | cleanup dst hash errato | PASS |
| T15 | cleanup src modificata | PASS |
| T16 | cleanup extra in src | PASS |
| T17 | src non autorizzato (enforce) | PASS |
| T18 | src=dst | PASS |
| T19 | overwrite / 2° preserve | PASS |
| T20 | cleanup non tocca preserve | PASS |
| T21 | cleanup senza confirm | PASS |
| T22 | plan | PASS |
| T23 | tmp isolato `g2b-pc-test-` | PASS |
| T24 | reale `/tmp/g2b-mongo-v4` intatta | PASS |

**SUMMARY PASS=24 FAIL=0 TOTAL=24 — exit 0**

---

## Output test (integrale sintetizzato)

Comando: `wsl python3 .../test_preserve_cleanup_g2b_v1.py` → **exit 0**  
Matrice stampata: tutte le righe `PASS` T01–T24 come sopra.  
Durante i test: sole directory sotto `/tmp/g2b-pc-test-*` (nessun accesso operativo a SRC/DST reali oltre snapshot T24).

---

## Stato directory reale

| Path | Stato post-implementazione |
|------|----------------------------|
| `/tmp/g2b-mongo-v4` | Intatta (T24); **non** cancellata / **non** alterata dai test |
| `/tmp/g2b-mongo-v4-preserved` | **Assente** |

---

## Limiti residui

- Test usano manifest sintetico (stessi **nomi**, hash diversi) tramite override di test; la manifest operativa resta quella dell’inventario.
- Integrità binario/FS sottostante non dimostrata oltre le primitive usate.
- Operazione reale ancora **non autorizzata**.

---

## Istruzioni operative future (solo dopo auth Founder)

```text
# 1) Solo piano
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --plan

# 2) Solo preservazione
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --preserve

# 3) Cleanup dopo preserve verificato
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --cleanup --i-confirm-cleanup

# Oppure sequenza unica:
wsl python3 /mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/preserve_cleanup_g2b_v1.py --preserve-and-cleanup --i-confirm-cleanup
```

Verificare hash dello script prima dell’uso operativo.  
Non eseguiti in questo incarico.

---

## Dichiarazioni

- Nessun `--preserve/--cleanup` sui path reali  
- Nessun probe/runner/suite  
- Nessuna modifica V4/V5/V6 preesistenti (solo nuovi file)  
- Nessun Git / remoto / `.env`

### IMPLEMENTATION AND ISOLATED TESTS PASS — READY FOR OPERATIONAL AUTHORIZATION
