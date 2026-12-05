# REPORT — G2-B Inventario read-only `/tmp/g2b-mongo-v4`

Data locale: 2026-12-03  
Attività: sola lettura — **nessuna esecuzione** di probe/helper — **nessuna modifica**

---

## 1. Verdetto sull’integrità della directory

| Voce | Valore |
|------|--------|
| Percorso | `/tmp/g2b-mongo-v4` |
| Esiste | Sì |
| Tipo (lstat) | Directory regolare (non symlink) |
| Mode | `0700` |
| UID/GID | 1000 / 1000 |
| Mtime | 2026-12-03T11:16:17 |
| Sottodirectory | Nessuna |
| Symlink / FIFO / device / socket | **Nessuno** |
| File regolari | **12** |
| File vuoti | 1 (`log_stderr.txt`) |
| Percorsi anomali / `..` | Non osservati nell’elenco |

La directory è **coerente e confinata** (solo file regolari sotto la root).  
**Non è vuota.** Contiene artefatti di suite/runner V4 precedenti, non i file staged del probe V4 attuale (`stdin_probe_staged.js`, `probe_debug_meta.txt`, ecc. assenti).

Per `probe_debug.sh` → `meta_io init-dir`: con questa directory presente l’esito atteso resta **STOP:META_DIR_EXISTS** (fail-closed corretto).

---

## 2. Inventario completo dei contenuti

Nessuna sottodirectory. Elenco flat (followlinks=false):

| Relativo | Tipo | Mode | Size | Mtime | Note |
|----------|------|------|------|-------|------|
| `baseline_after.txt` | reg | 0644 | 1585 | 2026-12-03T11:16:17 | evidenza baseline |
| `baseline_before.txt` | reg | 0644 | 1585 | 2026-12-03T11:11:24 | stesso hash di after |
| `last_probe_meta.txt` | reg | 0644 | 15 | 2026-12-03T11:16:39 | meta probe precedente (nome) |
| `log_stderr.txt` | reg | 0644 | 0 | 2026-12-03T11:16:14 | vuoto |
| `log_stdout.txt` | reg | 0644 | 77 | 2026-12-03T11:16:15 | log corto |
| `runner.log` | reg | 0644 | 77 | 2026-12-03T11:16:40 | stesso hash di log_stdout |
| `sample_bad_agg.js` | reg | 0644 | 147 | 2026-12-03T11:16:06 | fixture/sample |
| `scrub_selftest.txt` | reg | 0644 | 202 | 2026-12-03T11:16:38 | selftest scrub |
| `scrub_unit.out` | reg | 0644 | 186 | 2026-12-03T11:16:05 | output unit scrub |
| `suite_results.tsv` | reg | 0644 | 2960 | 2026-12-03T11:16:17 | risultati suite |
| `suite_summary.txt` | reg | 0644 | 15 | 2026-12-03T11:16:17 | summary |
| `suite_transcript.txt` | reg | 0644 | 18716 | 2026-12-03T11:16:17 | transcript suite (più grande) |

**Contenuti non riprodotti** in questo report (policy no-secret / no dump).  
Nomi tipici di diagnostica locale V4; nessun nome tipico `.env` / `credential` / `token` / `id_rsa`.

Riferimenti nominali al dominio probe/scrub: `last_probe_meta.txt`, `scrub_selftest.txt`, `scrub_unit.out`.  
Nessun file con nome uguale agli staged attuali del probe V4 hardenizzato.

---

## 3. Hash SHA-256 dei file regolari

| File | SHA-256 |
|------|---------|
| `baseline_after.txt` | `69a0e708c549957e82f701aa553ab5ebd9ce926a50f3b33794e94144b00e1a8f` |
| `baseline_before.txt` | `69a0e708c549957e82f701aa553ab5ebd9ce926a50f3b33794e94144b00e1a8f` |
| `last_probe_meta.txt` | `7330f5332eac627899355c7fefccb3ed49e02096025db0a0a0dbea155036d301` |
| `log_stderr.txt` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `log_stdout.txt` | `63b961d5eed93c705f5179b8e90acf8a932ad8b00dfc0f928ef3066f8da03fdb` |
| `runner.log` | `63b961d5eed93c705f5179b8e90acf8a932ad8b00dfc0f928ef3066f8da03fdb` |
| `sample_bad_agg.js` | `0598c8cdf68a61feee375a67c638042c82519432326275bd22fb5da099d99516` |
| `scrub_selftest.txt` | `9bd203f7a3c4d0e135459300680efa202f2a5c08efde408dc7763bf7298b75ba` |
| `scrub_unit.out` | `a6c9fee33e3d7a7a6bc9a377e97c71e4b9c72a2faa17e7d92e8152c487e04b86` |
| `suite_results.tsv` | `3b179054a22ceda68281303d5bf02c8f29a7710b82fcd54d6296168043dcee7a` |
| `suite_summary.txt` | `af0095218cd85c276f6c910b772cb6c2ae8a1476aacef5220db819d73b43ed6f` |
| `suite_transcript.txt` | `10fdb223e9529873ac794a13a6bbcc47d4947d700a91e12850879a3b58b0031f` |

Osservazioni hash: `baseline_before` ≡ `baseline_after`; `log_stdout` ≡ `runner.log`.

---

## 4. Anomalie / elementi da preservare

| Voce | Valutazione |
|------|-------------|
| Symlink / speciali | Nessuna anomalia |
| Dir riutilizzabile dal probe attuale | **No** — `init-dir` richiede assenza totale del path |
| Evidenze da preservare (se Founder vuole storico V4 suite) | `suite_transcript.txt`, `suite_results.tsv`, `suite_summary.txt`, `baseline_*.txt`, eventuali scrub/log |
| Sensibilità | Non dimostrata da nomi; **non** è stato dumpato il contenuto. Prima di archiviare altrove, Founder può richiedere scan dedicato |

---

## 5. Valutazione

**Cleanup necessario** per soddisfare la precondizione del probe V4 (`init-dir` esclusivo).

Opzioni (nessuna eseguita):

1. **Preservare poi cleanup:** copiare (con auth separata) i file evidenza sotto `.tmp-v4-build/` o archivio dedicato, verificare hash, poi rimuovere solo `/tmp/g2b-mongo-v4`.  
2. **Cleanup diretto:** se Founder dichiara le evidenze non necessarie, rimuovere solo quella directory.  
3. **Non cleanup:** probe resta non eseguibile con successo (STOP sicuro).

**Directory non riutilizzabile** così com’è per il probe hardenizzato.

---

## 6. Proposta cleanup (NON ESEGUITA)

**Perimetro esatto:** unicamente il path `/tmp/g2b-mongo-v4` (directory e i 12 file elencati).  
**Vietato:** altri path in `/tmp`, `.tmp-v4-build`, helper installati (`/tmp/probe_debug.sh`, meta_io, scrub, js, ecc.).

Procedura proposta (auth Founder separata, in ordine):

```text
1) (Opzionale) Archiviazione read-only dei file da preservare + verifica SHA-256
2) Verifica che il path da rimuovere sia esattamente /tmp/g2b-mongo-v4
3) Rimozione SOLO di /tmp/g2b-mongo-v4
4) Verifica: path assente
5) Solo dopo: eventuale auth esecuzione probe
```

Comando tipico da autorizzare esplicitamente in seguito (qui **non** eseguito):

```bash
# SOLO dopo firma Founder — esempio illustrativo
wsl rm -rf /tmp/g2b-mongo-v4
wsl test ! -e /tmp/g2b-mongo-v4
```

---

## Dichiarazioni

- Probe / helper / runner: **non eseguiti**  
- Contenuti file: **non stampati**  
- Nessuna cancellazione / modifica  
- Nessun accesso remoto / `.env` / Git  

### CONTENTS IDENTIFIED — CLEANUP PROPOSAL REQUIRED
