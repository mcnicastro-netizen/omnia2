# REPORT — G2B-44R Direct OpenSSH Experiment

Data: 2026-12-05  
Auth: Founder G2B-44R — **un solo** tentativo, monouso, **esausta**  
Esito: **FAIL** · discriminator `SSH_NEVER_LISTENED_OR_EXITED_EARLY`  
Connettività mongosh: **NON** stabilita (`mongosh_invoked=false`)

---

## 1. SHA e stessa esecuzione byte

| Voce | Valore |
|------|--------|
| Script | `.tmp-v4-build/_g2b44_direct_ssh_once.py` |
| SHA atteso | `5e45d143e7d56c0511566dea08efde63a82a1c7364ec495290e83627c04d337a` |
| SHA letto | `5e45d143e7d56c0511566dea08efde63a82a1c7364ec495290e83627c04d337a` |
| Match | **SÌ** |
| Esecuzione | stessi byte via `compile`+`exec` (`_g2b44r_exec_verified_once.py`) |
| Modifiche script durante run | **nessuna** |

---

## 2. Identità verificata

| Campo | Valore | OK |
|-------|--------|-----|
| project | omnia-api `1b31e62e-…` | sì |
| environment | production `4d1606dc-…` | sì |
| service | MongoDB `687fe570-…` | sì (`mongo_id_match`) |
| mkOx selected | false | sì |
| SSH user (SI id) | `1fdac099-d25e-4b6f-ae3c-5c96f68f393f` | sì (Founder) |
| Service ID usato come SSH user | **no** | sì |

`railway_connect_invoked=false`. Creds variables: ok. Retry: false. Attempts: 1.

---

## 3. Cronologia tentativo

| Voce | Valore |
|------|--------|
| Start UTC | `2026-12-05T13:39:44Z` |
| SSH argv | `ssh -N … -L 127.0.0.1:27118:127.0.0.1:27017 1fdac099-…@ssh.railway.com` |
| PID | 32 |
| `listen_ready` | **false** |
| `elapsed_s_to_ready` | 0.816 s |
| `early_exit_rc` | **255** |
| Hold 12 s | **non raggiunto** |
| mongosh | **non invocato** |

### stderr SSH (scrubbed)

```
[REDACTED_EMAIL]: Permission denied (no-ssh-key-offered-run-ssh-keygen-then-retry,publickey,keyboard-interactive).
```

Interpretazione osservata: il processo OpenSSH **esce subito** (rc 255) **prima** di aprire LISTEN su 27118. Il relay rifiuta l’autenticazione pubblica (`Permission denied` / messaggio Railway-style `no-ssh-key-offered-…`).

Questo è distinto da G2B-43R (`SPONTANEOUS_CHILD_DEATH` dopo LISTEN). Qui il tunnel **non nasce**.

---

## 4. Classificazione

| Discriminator G2B-44 | Applicabile? |
|----------------------|--------------|
| `SPONTANEOUS_CHILD_DEATH` | no (nessun listener) |
| `DEATH_ON_OR_AFTER_FIRST_CLIENT` | no |
| `HOLD_OK_THEN_MONGOSH_OK` / `MONGOSH_CONNECTED` | **no** |
| **`SSH_NEVER_LISTENED_OR_EXITED_EARLY`** | **sì** |

Reason: `TUNNEL_NOT_READY`  
Causa osservata: **fallimento autenticazione SSH verso `ssh.railway.com`** (permission denied / chiave non offerta o non accettata), non collasso post-LISTEN e non mongosh.

---

## 5. Cleanup

| Voce | Esito |
|------|--------|
| cleanup | `already_exited` (rc 255) |
| `port_27118_free_after` | **true** |
| `ss` indipendente post-run | **PORT_27118_FREE_CONFIRMED** |
| Exit code | **1** |

Nessun leftover. Nessun retry.

---

## 6. Perimetro rispettato

- Un solo tentativo OpenSSH diretto  
- No `railway connect`  
- No mkOx  
- No query/AGG/acquire/docs  
- No deploy/modifiche Production  
- Auth monouso **consumata**

---

## 7. Conclusione operativa

- **Non** abbiamo `MONGOSH_CONNECTED`.  
- Con SI id corretto, OpenSSH diretto fallisce in **auth verso il relay** prima del forwarding.  
- Il percorso `railway connect` (G2B-43R) invece apriva LISTEN e poi perdeva il figlio: problema diverso.  
- Prossimi passi (solo con **nuova** auth Founder): verificare registrazione chiave account Railway (`omnia-authb-wsl` / `id_ed25519`) rispetto a OpenSSH diretto, o altro meccanismo supportato — **non** ripetere G2B-44R senza nuova autorizzazione.

**STOP definitivo G2B-44R.**

---

## 8. SHA artefatti

| File | SHA-256 |
|------|---------|
| Script eseguito | `5e45d143e7d56c0511566dea08efde63a82a1c7364ec495290e83627c04d337a` |
| `g2b44_result.json` | `7a8f65f393c77ffacc50baa94c48a8c01ab7e5e3243f6ae2f29486b43e76e1b5` |
| Questo report (corpo pre-sezione auto-hash) | `d03867b450f9ac77f1c08ad853ab3e006f798f23299c7a03e14a8dc3c7733e36` al primo salvataggio; ricalcolare sul file completo se modificato |
