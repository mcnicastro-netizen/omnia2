# REPORT — G2B-26 Production Read-Only Acquisition

Data: 2026-12-05  
Autorizzazione Founder: **G2B-26** (consumata)  
Pacchetto: verificato G2B-25 · gate lifecycle G2B-24  
Ingresso previsto: `_g2b22_run_once.sh` → `_g2b22_acquire_once.py`

## Verdetto

**FAIL**

Causa: fallimento **pre-remoto** del launcher (`_g2b22_run_once.sh` CRLF).  
Nessun tunnel, nessun mongosh, nessuna acquisizione, nessun contatto MongoDB Production.

---

## 1. Precondizioni

| # | Controllo | Esito |
|---|-----------|-------|
| 1 | Report G2B-25 / percorso `run_once` → acquire | PASS (identificato) |
| 2 | SHA acquire = G2B-24/25 | PASS `929f53a3856cc4dd4c2fe2e8a6e040d13f2b5f30b041d0eea46ea8ff81d381f7` |
| 3 | SHA AGG invariato | PASS `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| 4 | Gate `pre_mongosh_tunnel_gate` presente in acquire | PASS (L125+, L736) |
| 5 | Tentativo G2B-26 non già consumato (pre-run) | PASS |
| 6 | Porta 27118 libera (pre-run) | PASS |
| 7 | Launcher eseguibile senza errori di shell | **FAIL** — CRLF |

Target autorizzato (non raggiunto in live): progetto `omnia-api` · env `production` · servizio `MongoDB` (mkOx escluso) · db `omnia`.

---

## 2. Tentativo unico — cronologia

| Voce | Valore |
|------|--------|
| Tentativi autorizzati | 1 |
| Tentativi eseguiti | 1 (solo avvio launcher) |
| Retry | **nessuno** (vietato; non eseguito) |
| `G2B26_START` (UTC) | `2026-12-05T08:41:02Z` |
| `G2B26_END` (UTC) | `2026-12-05T08:41:02Z` |
| Exit code | `2` |

### Output osservato

```text
/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build/_g2b22_run_once.sh: line 4: set: pipefail
: invalid option name
```

### Evidenza tecnica

- File: `_g2b22_run_once.sh`
- SHA: `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24`
- `od -c`: presenti `\r\n` (CRLF) subito dopo `bash`
- Bash interpreta `pipefail\r` → opzione invalida → exit 2 **prima** di `python3 _g2b22_acquire_once.py`

---

## 3. Tunnel / gate / acquisizione

| Voce | Esito |
|------|--------|
| Apertura tunnel | **non eseguita** |
| Gate pre-mongosh | **non raggiunto** |
| mongosh | **non invocato** |
| Conteggi / indici / metadati | **non acquisiti** |
| Lettura documenti | **no** |
| Scritture / dump / restore | **no** |
| Selezione MongoDB-mkOx | **no** |
| Modifiche codice/config/deploy | **no** |

---

## 4. Cleanup

| Voce | Esito |
|------|--------|
| Processo tunnel da terminare | nessuno avviato |
| Porta 27118 post-STOP | **libera** (`PORT_27118_FREE`) |
| Credenziali stampate | **no** |

---

## 5. SHA componenti (preflight)

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `929f53a3856cc4dd4c2fe2e8a6e040d13f2b5f30b041d0eea46ea8ff81d381f7` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| `_g2b22_run_once.sh` | `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24` |

---

## 6. Errori — senza recupero

1. **Launcher CRLF** — unico errore; blocco pre-remoto.
2. Nessun percorso alternativo tentato (acquire diretto / bootstrap / `tr`) — vietato come seconda esecuzione dopo errore nell’ambito G2B-26.
3. Correzione LF di `_g2b22_run_once.sh` **non** applicata qui (fuori perimetro; richiederebbe auth locale dedicata).

---

## 7. Consumo autorizzazione

**G2B-26: CONSUMATA** (anche in assenza di acquisizione Production, per mandato Founder).

Prossimo passo: decisione Founder (es. fix LF locale del solo `run_once.sh` + nuova auth acquisizione). Non rieseguire sotto G2B-26.

**Verdetto finale: FAIL**

STOP.
