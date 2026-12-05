# REPORT — G2B-44R2 Direct OpenSSH Experiment

Data: 2026-12-05  
Auth: Founder G2B-44R2 — **un solo** tentativo, monouso, **esausta**  
Esito: **PASS**  
Discriminator: **`HOLD_OK_THEN_MONGOSH_OK`**  
Reason: **`MONGOSH_CONNECTED`**

---

## 1. SHA e esecuzione

| Voce | Valore |
|------|--------|
| Script | `.tmp-v4-build/_g2b44_direct_ssh_once.py` |
| SHA atteso | `cd16612df4ed0ed8866e60d1330d2d3a3094c61533ef2a688c107e712eece273` |
| SHA letto/eseguito | `cd16612df4ed0ed8866e60d1330d2d3a3094c61533ef2a688c107e712eece273` |
| Match | **SÌ** |
| Esecuzione | stessi byte (`_g2b44r2_exec_verified_once.py`) |
| Retry | **nessuno** |

---

## 2. Identità

| Campo | Valore | OK |
|-------|--------|-----|
| project | omnia-api | sì |
| environment | production | sì |
| service | MongoDB `687fe570-…` | sì |
| mkOx selected | false | sì |
| SSH user (SI) | `1fdac099-d25e-4b6f-ae3c-5c96f68f393f` | sì |
| `railway_connect_invoked` | false | sì |
| Chiave | `/home/omnia/.ssh/omnia_railway_ed25519` | sì |
| Fingerprint | `SHA256:MoJoO2GD4wni7mg7fGUAxDPHpYpzX4Ya2pxjmwZqjq4` | sì |
| Presentazione | `SSH_KEY_PRESENTABLE_FILE` (no passphrase) | sì |

---

## 3. Cronologia

| Fase | Esito |
|------|--------|
| Start UTC | `2026-12-05T14:06:04Z` |
| End UTC | `2026-12-05T14:06:21Z` |
| Tunnel ready | 1.035 s · LISTEN `127.0.0.1:27118` · ssh pid **168** (owner direct) |
| Stability | 440 ms (≥400) PASS |
| Hold senza mongosh | **12.034 s** · `child_died_during_hold=false` · 113 sample OK |
| mongosh | **1×** `quit(0)` · rc **0** · `MONGOSH_CONNECTED` |
| Post snapshot | listener ancora up, proc alive |
| Query/AGG/docs | **no** |

---

## 4. Classificazione

**`HOLD_OK_THEN_MONGOSH_OK`**

Interpretazione: OpenSSH diretto con Service Instance ID + chiave workspace presentabile **mantiene** il tunnel per 12s e consente handshake mongosh.  
Diverso da G2B-43R (`SPONTANEOUS_CHILD_DEATH` su `railway connect`) e da G2B-44R (`no-ssh-key-offered` su chiave bloccata).

---

## 5. Cleanup

| Voce | Esito |
|------|--------|
| cleanup | terminated · pid 168 · rc 0 |
| `port_27118_free_after` | **true** |
| `ss` indipendente | **PORT_27118_FREE_CONFIRMED** |
| Exit code launcher | **0** |

---

## 6. Conclusione

- Obiettivo connettività del giorno: **raggiunto** (`MONGOSH_CONNECTED`).  
- Acquisizione RO: **non** eseguita (fuori perimetro; richiede auth separata).  
- Auth G2B-44R2: **consumata**.  
- **STOP** — nessun altro remoto senza nuova autorizzazione Founder.

---

## 7. SHA artefatti

| File | SHA-256 |
|------|---------|
| Script eseguito | `cd16612df4ed0ed8866e60d1330d2d3a3094c61533ef2a688c107e712eece273` |
| `g2b44_result.json` | *(post-hash)* |
| Questo report | *(post-hash)* |
