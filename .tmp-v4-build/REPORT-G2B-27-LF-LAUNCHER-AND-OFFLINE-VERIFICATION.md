# REPORT — G2B-27 LF Launcher Normalization and Offline Verification

Data: 2026-12-05  
Autorizzazione: **G2B-27** — solo normalizzazione LF di `_g2b22_run_once.sh` + verifiche offline  
G2B-26: chiuso FAIL · auth consumata · **nessun** nuovo tentativo Production

## Verdetto

**PASS**

---

## 1. Diagnosi iniziale

| Voce | Valore |
|------|--------|
| File | `.tmp-v4-build/_g2b22_run_once.sh` |
| Formato pre | CRLF (`\r\n`) — confermato `od -c` e G2B-26 |
| SHA-256 iniziale | `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24` |
| CR count iniziale | `36` |
| Byte iniziali | `1283` |
| Controlli sicurezza iniziali | L9–16: `G2B22A_STATIC_ACCEPTANCE=1` → exit 90; assenza `G2B22_EXECUTE=1` → exit 91 **prima** di mkdir/export/python |
| Modifica logica richiesta? | **No** — sola conversione fine riga |

---

## 2. Implementazione

| Voce | Valore |
|------|--------|
| File modificato | **solo** `_g2b22_run_once.sh` |
| Operazione | CRLF → LF (rimozione byte `0x0D`) |
| Istruzioni / ordine / variabili / auth / comportamento | **invariati** |
| Altri file (acquire, AGG, runner, lib, test, altri launcher) | **non toccati** |

### Prova sola conversione CRLF → LF

| Metrica | Valore |
|---------|--------|
| CR prima | 36 |
| CR dopo | 0 |
| Byte prima | 1283 |
| Byte dopo | 1247 |
| Delta byte | **36** (= CR rimossi) |

Quindi: contenuto logico identico; unica differenza = eliminazione dei 36 CR.

---

## 3. Verifiche offline (eseguite)

| # | Controllo | Comando / metodo | Exit / risultato |
|---|-----------|------------------|------------------|
| 1 | Assenza CR | `od -c` head: `bash \n` (non `\r\n`); CR count post = 0 | **PASS** |
| 2 | Terminazioni LF | solo `\n` in testa file | **PASS** |
| 3 | Sintassi Bash | `bash -n _g2b22_run_once.sh` | **BASH_N_RC=0** |
| 4 | Diff logica = solo LF | delta byte = CR_BEFORE | **PASS** |
| 5 | Stop senza auth | `env -u G2B22_* bash _g2b22_run_once.sh` | output `STOP:G2B22_EXECUTE_REQUIRED` · **NO_AUTH_RC=91** |
| 6 | Nessuna op remota | arresto a L13–16 prima di `python3`; porta 27118 libera | **PASS** |
| 7 | SHA finale | `sha256sum` | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |

### Conferma esplicita non-raggiungimento

- Railway CLI: **non invocato**
- Tunnel: **non aperto** (porta `27118` libera post-test)
- mongosh: **non invocato**
- MongoDB Production: **non raggiunto**

Nessuna variabile Founder/LIVE_AUTH impostata nel test no-auth.

---

## 4. SHA

| Stato | SHA-256 |
|-------|---------|
| Iniziale (CRLF) | `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24` |
| Finale (LF) | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |

---

## 5. Criteri di accettazione

| Criterio | Stato |
|----------|--------|
| Solo `_g2b22_run_once.sh` modificato | sì |
| Contenuto logico invariato | sì |
| CR assenti | sì |
| `bash -n` exit 0 | sì |
| Stop sicuro senza auth | sì (exit 91) |
| Nessuna operazione remota | sì |

**Verdetto finale: PASS**

G2B-27 **non** autorizza Production. STOP.
