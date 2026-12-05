# REPORT — G2B-43R Remote Connectivity Experiment

Data: 2026-12-05  
Auth: Founder G2B-43R — **un solo** tentativo, script pinato, **no** acquire/AGG/query  
Esito: **SPONTANEOUS_CHILD_DEATH**  
Connettività mongosh: **NON** stabilita (`mongosh_invoked=false`)

---

## 1. SHA verificato e stessa esecuzione byte

| Voce | Valore |
|------|--------|
| Script autorizzato | `.tmp-v4-build/_g2b43_connectivity_once.py` |
| SHA-256 atteso | `7615d98d1951e7ca5bb396b3d319ac3bdff417c30645238d6313ae6b9efc7ba8` |
| SHA-256 sui byte letti | `7615d98d1951e7ca5bb396b3d319ac3bdff417c30645238d6313ae6b9efc7ba8` |
| Match | **SÌ** |
| Esecuzione | `compile(data)` + `exec` degli **stessi byte** (launcher `_g2b43r_exec_verified_once.py`) — file **non** riaperto dopo l’hash |
| Armamento | `G2B43_REMOTE_CONNECTIVITY=1`, `G2B43_HOLD_S=12` |
| Modifiche allo script | **nessuna** |

Log launcher: `G2B43R_SHA_MATCH` → `G2B43R_EXEC_SAME_BYTES_START` → `G2B43 FAIL SPONTANEOUS_CHILD_DEATH`.

---

## 2. Identità Railway

| Campo | Valore | OK |
|-------|--------|-----|
| project | omnia-api `1b31e62e-7ba7-4082-b643-72d221ee7fbe` | sì |
| environment | production `4d1606dc-6676-4b09-b088-7fececcd475b` | sì |
| service | MongoDB `687fe570-6b09-40e5-957e-7fac91f5c93e` | sì (`mongo_id_match=true`) |
| mkOx present | true | — |
| mkOx selected | **false** | sì |
| creds | `from_user_pass`, `creds_ok=true` | sì |
| porta | 27118 / `127.0.0.1` | sì |

---

## 3. Timestamp e durata

| Voce | Valore |
|------|--------|
| Gate / pin UTC | `2026-12-05T13:12:12Z` |
| Post-hold snapshot UTC | `2026-12-05T13:12:13Z` |
| Ready tunnel | `elapsed_s_to_ready=2.136` |
| Stabilità pre-hold | `stable_ms_observed=435` (richiesti 400) |
| Hold richiesto | **12.0 s** |
| Hold effettivo fino a morte figlio | **0.63 s** |
| Durata wall launcher (approx) | ~13 s (exit prima del hold completo) |
| Exit code processo | **1** |

---

## 4. Cronologia SSH / listener

| Fase | Stato |
|------|--------|
| Banner Railway | `MongoDB tunnel open` (User/Password **[REDACTED]** via scrub) |
| Parent `railway` | pid **32**, vivo per tutto l’esperimento fino al cleanup |
| Listener SSH | pid **44**, `LISTEN 127.0.0.1:27118`, owner relation **descendant** |
| Gate | `TUNNEL_LISTENER_OWNER_DESCENDANT` PASS |
| Pin | owner 44 / starttime 828 |
| Stability | `TUNNEL_LISTENER_STABLE` PASS |
| Hold t≈0.21–0.53 s | `TUNNEL_LISTENER_PIN_OK`, listening true |
| Hold t=**0.63 s** | `TUNNEL_LISTENER_LOST`, listening **false** |
| Post snapshot | `listening=false`, `listener_owner_pid=null`, **proc_alive=true** (32); pid 44 assente dall’albero |
| Mongosh | **non invocato** |

---

## 5. Tentativo mongosh

**Non eseguito** (`mongosh_invoked=false`), perché il discriminator ha chiuso l’esperimento durante l’hold senza client.

argv previsto dallo script (non raggiunto): `mongosh URI --norc --quiet --eval quit(0)`.

---

## 6. Classificazione esito

**`SPONTANEOUS_CHILD_DEATH`**

Reason: `TUNNEL_SSH_CHILD_EXITED_DURING_HOLD`

Interpretazione vincolante per G2B-43R:

1. ~~SSH muore durante i 12 s~~ → **CONFERMATO** (a 0.63 s, senza mongosh)  
2. SSH sopravvive all’attesa ma muore al collegamento mongosh → **non applicabile** (mongosh non raggiunto)  
3. `MONGOSH_CONNECTED` → **NO**

Il collasso del forwarder è **indipendente dal primo client TCP**.

---

## 7. Cleanup e porta 27118

| Voce | Esito |
|------|--------|
| `cleanup.cleaned` | true |
| `cleanup.reason` | terminated |
| `cleanup.pid/pgid` | 32 / 32 |
| Verifica indipendente post-run (`ss -ltn`) | **PORT_27118_FREE** |
| Campo JSON `port_27118_free_after` | assente su questo early-exit (nota G2B-43 statica); evidenza ss esterna: libera |

Nessun leftover tunnel osservato.

---

## 8. Conformità perimetro

| Divieto | Rispettato |
|---------|------------|
| Retry / secondo tentativo | sì (`retry=false`, attempts=1) |
| AGG / query / documenti / acquire | sì (flags false; mongosh non partito) |
| mkOx | non selezionato |
| Deploy / scrittura Production | sì |
| Secret in chiaro nel result | User/Password banner **[REDACTED]** |

Artefatto: `/tmp/g2b43-connectivity/g2b43_result.json` + copia staging `g2b43_result.json`.

---

## 9. Conclusione operativa

- **Non** abbiamo `MONGOSH_CONNECTED`.  
- Il componente che interrompe la connessione è il **ciclo di vita del figlio SSH / forward Railway**: il listener locale sparisce **spontaneamente** (~0.6 s dopo stabilità), mentre il padre CLI resta vivo.  
- Ulteriori tighten del gate locale **non** risolveranno questo esito: serve intervento sul lato Railway/SSH (o modalità di `railway connect`) con **nuova** auth Founder.  
- **STOP definitivo** G2B-43R: nessun altro collegamento senza nuova autorizzazione.

---

## 10. SHA artefatti

| File | SHA-256 |
|------|---------|
| `_g2b43_connectivity_once.py` (eseguito) | `7615d98d1951e7ca5bb396b3d319ac3bdff417c30645238d6313ae6b9efc7ba8` |
| `g2b43_result.json` (staging) | `41e7882c9beb6320283d2d57519b7d77c7061d33c3228b77fa7b7d09c9efd31c` |
| Questo report | calcolare con `sha256sum` sul file completo dopo consegna |
