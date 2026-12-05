# REPORT — G2-B V5.1.2 Post-Install Verification (read-only)

Data: 2026-12-04  
Mandato: **sola lettura** — nessuna installazione, nessun probe, nessuna modifica

---

## 1. Verdetto finale

### PASS



---

## 2. Artefatti installati — hash / tipo / permessi / CRLF

| Path | Exists | Symlink | Regular | Mode (got/exp) | CR | SHA match | SHA effettivo |
|------|--------|---------|---------|----------------|----|-----------|---------------|
| `/tmp/g2b_mongo_ro_meta_io_v5_1_2.py` | True | False | True | 0o600/0o600 | 0 | True | `a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7` |
| `/tmp/g2b_mongo_ro_load_telemetry_v5_1_2.py` | True | False | True | 0o600/0o600 | 0 | True | `6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad` |
| `/tmp/probe_debug_v5_1_2.sh` | True | False | True | 0o700/0o700 | 0 | True | `8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e` |

### Hash attesi

| Path | Atteso |
|------|--------|
| meta_io | `a3553aa561f6ffff1171f0df1cac287d82804340e2b331543a3c0df46faa65a7` |
| load_telemetry | `6f652c9241caf5a0ef635947406725e7c7193aa21a6b2c39fe0e9d709317fdad` |
| probe_debug | `8eeaf556a8c3cd3779c5da9ff41291b0797f6e253fc54b5d4d10f8067d4d504e` |

---

## 3. `bash -n` (senza esecuzione)

```text
comando: bash -n /tmp/probe_debug_v5_1_2.sh
exit code: 0
stdout: ''
stderr: ''
```

---

## 4. OUT_DIR

`/tmp/g2b-mongo-v5-1-2` lexists = **False**  
Atteso: assente. Esito: **PASS**

---

## 5. Versioni precedenti V5.1.1 (immutabilità)

| Artefatto | Atteso storico | Riscontrato | Match |
|-----------|----------------|-------------|-------|
| `g2b_mongo_ro_meta_io_v5_1_1.py` | `7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049` | `7986013282706c661ed10bcf9ca1c9afcec44c7544c97a01b20605f1ab49c049` | **YES** |
| `probe_debug_v5_1_1.sh` | `5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d` | `5cd559cd54ec9d30f0eabb94a1bb7d4acebc23f50f0a4517850db8a06526757d` | **YES** |

---

## 6. Matrice controllo / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Tre file presenti | exists checks | **PASS** |
| SHA-256 match | tabella §2 | **PASS** |
| Non symlink | lstat | **PASS** |
| File regolari | S_ISREG | **PASS** |
| Permessi 0600/0700 | mode bits | **PASS** |
| No CRLF in shell | CR count probe | **PASS** |
| bash -n | rc=0 | **PASS** |
| OUT_DIR assente | lexists=False | **PASS** |
| V5.1.1 immutati | hash storico | **PASS** |
| Nessuna modifica effettuata | mandato rispettato | **PASS** |

---

## 7. Anomalie / limitazioni

- Nessuna anomalia rilevata.

---

## 8. Attività non eseguite

- nessuna installazione
- nessuna esecuzione probe / mongosh
- nessun runner / suite G2-B
- nessun accesso remoto / credenziali
- nessuna modifica/cancellazione in `/tmp`
- nessun commit/push

---

## 9. Conclusione

Verdetto: **PASS**

Il probe **non** è autorizzato da questo incarico. Attendere nuova autorizzazione Founder.

STOP.
