# REPORT — G2B-45 SSH Key Presentation Check

Data: 2026-12-05  
Mandato: verifica **locale** mirata · preparazione G2B-44R2 · **nessun** remoto  
Vincoli: no SSH remoto, no Railway remoto, no mongosh, no Production, no leak chiave privata

## Esito

**NON_PASS (presentazione runtime non dimostrata)**

```
ARGV_SELEZIONE_CHIAVE: OK (-i assoluto + IdentitiesOnly=yes)
FINGERPRINT_PUB/PRIV: OK (match chiave registrata)
PRESENTAZIONE_RUNTIME: FAIL — chiave privata cifrata + nessun ssh-agent
DATO / AZIONE MANCANTE (unica): sbloccare la chiave in ssh-agent prima di G2B-44R2
```

Connettività remota: **non** tentata.

---

## 1. Coppia chiavi locale

| Voce | Esito |
|------|--------|
| `~/.ssh/id_ed25519` | presente (mode 600) |
| `~/.ssh/id_ed25519.pub` | presente (mode 644) |
| Commento | `omnia-authb-wsl` |
| Blob pubblico | coincide con la riga registrata su Railway |
| Fingerprint SHA256 **pub** | `SHA256:FpskDb4JnTuDmisTnOcUd+LndRwvMmDVkfsYt1yOi+s` |
| Fingerprint SHA256 **priv** | `SHA256:FpskDb4JnTuDmisTnOcUd+LndRwvMmDVkfsYt1yOi+s` (match) |

Nessuna passphrase o chiave privata stampata.

---

## 2. Comando OpenSSH effettivo nello script

`build_ssh_argv` (post G2B-45) include in modo esplicito:

- `-i /home/omnia/.ssh/id_ed25519` (**path assoluto** via `resolve()`)
- `-o IdentitiesOnly=yes`
- `-o BatchMode=yes`
- `-N`, `-L 127.0.0.1:27118:127.0.0.1:27017`
- user = Service Instance ID (da env), host `ssh.railway.com`

Quindi lo script **punta** alla chiave corretta. Non usa `railway connect`.

---

## 3. Perché G2B-44R ha visto `no-ssh-key-offered`

Verifica locale:

- `ssh-keygen -y -f id_ed25519 -P ''` → **FAIL**: *incorrect passphrase supplied to decrypt private key*
- `ssh-add -l` → **FAIL**: *Could not open a connection to your authentication agent*
- `SSH_AUTH_SOCK` → non impostato

Con `BatchMode=yes` OpenSSH **non** può chiedere la passphrase → non offre la chiave → messaggio Railway coerente con G2B-44R.

Registrare la **pubblica** su Railway era necessario ma **non sufficiente**: la privata deve essere utilizzabile al momento del `ssh`.

---

## 4. Correzione script (solo selezione / gate chiave)

File: `_g2b44_direct_ssh_once.py`

SHA-256 aggiornato:

`9d9704165f8e511d9430cf82396300f9526d1669d7b654178c3a89dde29fc84d`

Aggiunto:

- pin fingerprint/blob pubblici attesi
- `verify_ssh_key_material()` prima di qualsiasi SSH
- fail-closed `SSH_PRIVATE_KEY_LOCKED_NO_AGENT` se non presentabile
- `-i` forzato su path assoluto

Il resto del perimetro G2B-44/44C è invariato.

---

## 5. Test offline

`_g2b44_offline_suite.py` → **PASSED 13 / FAILED 0**  
T13 conferma fingerprint match e reason live `SSH_PRIVATE_KEY_LOCKED_NO_AGENT`.

---

## 6. Unica azione Founder prima di G2B-44R2

Nel WSL (una volta, interattivo):

```bash
eval "$(ssh-agent -s)"
ssh-add /home/omnia/.ssh/id_ed25519
ssh-add -l -E sha256
```

Deve comparire: `SHA256:FpskDb4JnTuDmisTnOcUd+LndRwvMmDVkfsYt1yOi+s`

**Importante:** lo stesso agente deve essere vivo nella sessione che eseguirà G2B-44R2 (`SSH_AUTH_SOCK` ereditato).

Poi si può emettere G2B-44R2 con SHA:

`9d9704165f8e511d9430cf82396300f9526d1669d7b654178c3a89dde29fc84d`

---

## 7. STOP

- Verifica locale completata.  
- **Nessuna** esecuzione remota.  
- G2B-45 **non** è PASS sulla presentazione runtime finché manca `ssh-add`.  
- Nessun altro audit: solo sblocco agente → auth G2B-44R2.
