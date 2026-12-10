# REPORT — G2B-39R Regolarizzazione pin fuori scope

Data: 2026-12-05  
Mandato: verifica documentale/procedurale · **nessuna** modifica file sotto esame · **nessuna** esecuzione runner/launcher/suite · **nessuna** Production  
Oggetto: sola variabile `EXPECTED_ACQUIRE_SHA` in `_g2b22_run_once.sh`

## Verdetto

**PASS** (con registrazione proposta di scostamento procedurale circoscritto)

| Controllo | Esito | Base |
|-----------|-------|------|
| Pin = SHA-256 attuale di acquire | **PASS** | contenuto file + `sha256sum` |
| Differenza launcher limitata al pin vs baseline G2B-39 | **PASS** | ispezione contenuto completo attuale vs testo G2B-39 noto |
| `G2B22_LIVE_AUTH` invariata | **PASS** | confronto letterale con stringa attesa G2B-22 |
| Report IPv6 documenta modifica pin + motivo | **PASS** (formulazione “solo pin”, non la frase “fuori scope”) | testo report |
| Ripristino vecchio pin / ulteriori edit | **non eseguiti** | conforme STOP |

**Proposta:** registrare l’aggiornamento del pin come **scostamento procedurale circoscritto** (necessario alla coerenza P8 dopo fix IPv6; eseguito fuori dai tre file autorizzati in quel mandato). **Nessuna ulteriore alterazione file.**

---

## 1. SHA-256 attuali (misurati ora)

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `d861d62c2dfda178fac6b23ff4d12ff1beb952b2acba21616c3d86ab38c8cb0e` |
| `_g2b22_run_once.sh` | `35da8f2f2fc9f9bb60b837c4d5c13fec09d8a54ec9d08eda50481a6b46f9c5fe` |
| `REPORT-G2B-39-IPV6-FAIL-CLOSED-IMPLEMENTATION.md` | `cd44f7a295a8931f3271a811ffbe5afc75a19a64adc7d5dc28080a09b5f4d6f0` |

Comando usato: `sha256sum` sui path `.tmp-v4-build/…` (sola lettura hash).  
**Non** eseguiti: runner, launcher, suite Python, mongosh, Railway.

---

## 2. Coerenza del pin (verificata sul contenuto)

Valore attuale in `_g2b22_run_once.sh` L12:

```text
EXPECTED_ACQUIRE_SHA="d861d62c2dfda178fac6b23ff4d12ff1beb952b2acba21616c3d86ab38c8cb0e"
```

SHA-256 misurato di `_g2b22_acquire_once.py`:

```text
d861d62c2dfda178fac6b23ff4d12ff1beb952b2acba21616c3d86ab38c8cb0e
```

**Corrispondenza: esatta.**

---

## 3. Confronto puntuale della modifica al launcher

### Baseline dichiarata (post G2B-39, pre fix IPv6)

| Voce | Valore |
|------|--------|
| Acquire | `a93257b52cd293b0be22b5b6cd5dd0c1192a1e404028cdd8af362ee70237cd0f` |
| `run_once` file | `ba6acba43fc96906aa39fcb012bc0b83d4871123d6d0ed2fcea81b5861d5421a` |
| Pin atteso in quel momento | stesso SHA acquire `a93257b5…` |

### Stato attuale

| Voce | Valore |
|------|--------|
| Acquire | `d861d62c…` |
| `run_once` file | `35da8f2f…` |
| Pin | `d861d62c…` |

### Differenza osservata sul contenuto di `run_once`

Ispezione integrale del file attuale (51 righe): unica differenza sostanziale rispetto al launcher G2B-39 noto è la **riga 12** `EXPECTED_ACQUIRE_SHA="…"`.

Restano invariati, tra l’altro:

- commenti / `set -euo pipefail` / path `STAGING` / `SCRIPT` / `OUT`
- gate `G2B22A_STATIC_ACCEPTANCE` / `G2B22_EXECUTE`
- blocco mismatch exit 92
- `export G2B22_OUT` / `EXECUTE` / `ALLOW_ACQUIRE`
- **`G2B22_LIVE_AUTH='OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — …'`** (invariata)
- echo start/end, invocazione `python3 "$SCRIPT"`, copia result

**Nessuna altra differenza strutturale rilevata** nel testo attuale.

Nota metodologica: la ricostruzione crittografica “sostituisci pin → ricalcola SHA == `ba6acba4…`” **non** è stata eseguita in questa sessione (comando di ricostruzione non autorizzato/skippato). La conclusione “solo pin” poggia quindi su **ispezione del contenuto effettivo** del launcher attuale confrontato con la baseline documentata G2B-39, non su un secondo `sha256sum` del file ricostruito.

---

## 4. `G2B22_LIVE_AUTH`

Valore attuale (L37), verificato letterale:

`OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-22 — ACQUISIZIONE CONTROLLATA DI SOLE AGGREGAZIONI READ-ONLY SU MONGODB RAILWAY PRODUCTION — DATABASE omnia — SOLO CONTEGGI, INDICI E METADATI — NESSUNA LETTURA DOCUMENTI, NESSUNA SCRITTURA, NESSUN DUMP/RESTORE, NESSUNA MODIFICA O DEPLOY`

Allineato alla stringa attesa del pacchetto G2B-22 / `G2B22_AUTH_EXPECTED` in acquire. **Nessuna rietichettatura.**

---

## 5. Documentazione nel report IPv6

Il report `REPORT-G2B-39-IPV6-FAIL-CLOSED-IMPLEMENTATION.md` contiene:

- tabella §1: `_g2b22_run_once.sh` | **solo pin** | aggiornamento `EXPECTED_ACQUIRE_SHA`…
- §4: SHA prima `ba6acba4…` / dopo `35da8f2f…` e pin `d861d62c…`
- §5: “Pin run_once aggiornato solo per coerenza SHA acquire”

**Fatto:** motiva la modifica (coerenza pin P8).  
**Limite formulazione:** non usa esplicitamente le parole “fuori scope / fuori perimetro autorizzato”; la natura procedurale emerge dal contrasto col perimetro a tre file dell’auth IPv6.

Per G2B-39R questo è considerato **sufficiente a documentare fatto + motivo**, con raccomandazione di registrare formalmente lo scostamento in sede Founder.

---

## 6. Discrepanze

| Voce | Stato |
|------|--------|
| Pin ≠ acquire | **nessuna** |
| Differenze launcher oltre al pin (da ispezione testo) | **nessuna rilevata** |
| Auth string alterata | **nessuna** |
| Ripristino pin vecchio | **non fatto** (corretto: renderebbe incoerente il runner) |
| Proof hash ricostruito == baseline `ba6acba4` | **non rieseguita** in G2B-39R (limite metodologico di questa verifica) |

---

## 7. Registrazione proposta (senza alterare file)

> **Scostamento procedurale circoscritto G2B-39 / IPv6:** durante l’implementazione fail-closed `::`, Cursor ha aggiornato `EXPECTED_ACQUIRE_SHA` in `_g2b22_run_once.sh` sebbene quel file non fosse tra i tre autorizzati. La modifica è limitata al pin, necessaria alla coerenza con acquire `d861d62c…`, auth invariata. Si regularizza con G2B-39R senza rollback e senza ulteriori edit.

---

## 8. Sicurezza / STOP

- Nessuna modifica ai file di acquisizione/launcher/report IPv6 in questo step (oltre alla creazione di **questo** report G2B-39R).
- Nessun runner, launcher, suite, tunnel, mongosh, Railway, Production.

**STOP G2B-39R.** Attendere decisione Founder. Nessun G2B-40 / Production.
