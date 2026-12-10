# REPORT — G2B-44 Direct OpenSSH Tunnel Readiness

Data: 2026-12-05  
Mandato: **solo preparazione locale** · **nessuna** connessione Railway/SSH · **nessun** mongosh  
Riferimento fallimento: G2B-43R `SPONTANEOUS_CHILD_DEATH` (listener SSH morto a ~0.63s senza client)

## Esito readiness

**READY_FOR_FOUNDER_AUTH — con limitazione dichiarata sull’identificativo SSH**

```
CAUSA_WRAPPER: bypass progettato (niente railway connect)
SSH_USER: service ID 687fe570… (guidance pubblica Railway)
SERVICE_INSTANCE_NODE_ID: non ricavabile dalle evidenze locali scrubbed → NON inventato
```

Connettività: **non** dichiarata risolta. Esperimento diretto **non** eseguito.

---

## 1. Perché questo bypass

G2B-43R ha dimostrato che il figlio SSH del percorso `railway connect --tunnel-only` muore **spontaneamente**.  
Documentazione Railway supporta forwarding OpenSSH diretto verso `ssh.railway.com`.  
CLI installata **5.77.1** (ELF `bin/railway`) incorpora `-N`, `-L`, `ExitOnForwardFailure=yes`, `BatchMode=yes`, `StrictHostKeyChecking=accept-new` — coerente col comando diretto preparato.

---

## 2. Identificativi (solo evidenze locali)

| Concetto | Valore | Fonte | Uso SSH |
|----------|--------|-------|---------|
| Project | omnia-api `1b31e62e-…` | G2B-43R / pin | identity |
| Environment | production `4d1606dc-…` | G2B-43R / pin | identity |
| **Service ID** MongoDB | **`687fe570-6b09-40e5-957e-7fac91f5c93e`** | service list / status | **SSH username (default)** |
| Runtime instance RUNNING | `1b4222d3-4d06-4a2f-a96a-a8b0c5a78288` | g2b21 status (before serviceId MongoDB) | **non** usato come user |
| Deployment | `40e01363-b61f-4c7e-8bec-c6e666b42250` | stesso blocco | metadato |
| GraphQL `serviceInstance.node.id` | **non estratto** (JSON scrubbed senza campo `id` esplicito sul nodo) | g2b21/g2b19 | **mancante** |

Guidance pubblica Railway (station): *“The SSH username is the service's ID”*.  
Quindi lo script pinna `SSH_USER=687fe570…` salvo override esplicito Founder `G2B44_SSH_USER`.

**Non** si usa `1b4222d3…` come username: è l’id di *runtime instance* del deployment, concetto distinto.

---

## 3. Comando OpenSSH esatto (preparato)

```bash
ssh -N \
  -o BatchMode=yes \
  -o ExitOnForwardFailure=yes \
  -o StrictHostKeyChecking=accept-new \
  -o IdentitiesOnly=yes \
  -o ConnectTimeout=15 \
  -i /home/omnia/.ssh/id_ed25519 \
  -L 127.0.0.1:27118:127.0.0.1:27017 \
  687fe570-6b09-40e5-957e-7fac91f5c93e@ssh.railway.com
```

| Elemento | Valore |
|----------|--------|
| Destinazione | `687fe570-…@ssh.railway.com` |
| Forward | locale `127.0.0.1:27118` → remoto `127.0.0.1:27017` |
| Shell remota | **no** (`-N`) |
| Wrapper `railway connect` | **no** |
| Chiave | `/home/omnia/.ssh/id_ed25519` (presente; **no** `~/.ssh/config`) |

### Rischio residuo noto (storico G2B-21)

In G2B-21 il relay rispose:  
`port forwarding rides your dev.new session: run ssh -L ... with a shell or command, not -N`.  
La CLI 5.77.1 **continua** a usare `-N` nei binari. L’esperimento G2B-44R serve proprio a vedere se OpenSSH diretto con `-N` (stesso modello CLI) sopravvive 12s oppure fallisce con evidenza SSH pura.

---

## 4. Script preparato

`.tmp-v4-build/_g2b44_direct_ssh_once.py`

SHA-256:

`e68d25f54456c20e45ff79db64d8a749d6e5e467b11cc57a955ee737cf0baada`

Comportamento (quando armato):

1. Gate `G2B44_DIRECT_SSH=1` (+ opz. `G2B44_EXPECTED_SHA`, `G2B44_HOLD_S`, `G2B44_SSH_USER`)
2. Self-SHA check
3. Identity `service list` (MongoDB id match; mkOx non selected) — **non** `railway connect`
4. Creds via `railway variables` (non connect)
5. Un solo `Popen(ssh_argv)`
6. Gate + pin + stabilità 400 ms
7. Hold 12 s con monitor continuo
8. Se sopravvive: un solo `mongosh URI --norc --quiet --eval quit(0)`
9. Cleanup + `ss` porta libera su **ogni** path (incluso early-fail)
10. Discriminator: `SPONTANEOUS_CHILD_DEATH` | `DEATH_ON_OR_AFTER_FIRST_CLIENT` | `HOLD_OK_THEN_MONGOSH_OK`

---

## 5. Test offline

Suite: `_g2b44_offline_suite.py`  
Risultato: **PASSED 12 / FAILED 0** (`g2b44_offline_result.json`)

Coprono: argv OpenSSH, assenza `connect` nel Popen, un mongosh `quit(0)`, retry=0, hold 12, SSH user=service id, arming gate, scrub, tre discriminator, port-free, no query ops, self-SHA.

---

## 6. Configurazione locale verificata

| Voce | Stato |
|------|--------|
| CLI `@railway/cli` | **5.77.1** (latest check 5.77.2) |
| Chiave `id_ed25519` | presente |
| `~/.ssh/config` | assente |
| `ssh.railway.com` in known_hosts | presente (file exists; non riprobe) |

---

## 7. Autorizzazione Founder necessaria (G2B-44R)

Testo suggerito:

```
OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-44R — UNICO TEST OPENSSH DIRETTO

Scope: UNA esecuzione di
  G2B44_DIRECT_SSH=1 \
  G2B44_EXPECTED_SHA=e68d25f54456c20e45ff79db64d8a749d6e5e467b11cc57a955ee737cf0baada \
  G2B44_HOLD_S=12 \
  python3 .tmp-v4-build/_g2b44_direct_ssh_once.py

Consentito: OpenSSH diretto come da script; railway service list + variables (no connect);
un mongosh quit(0); evidenze; cleanup.
Vietato: railway connect; retry; AGG/query/docs/acquire; mkOx; deploy.
SSH user default = service ID 687fe570… salvo G2B44_SSH_USER esplicito Founder.
STOP dopo un tentativo.
```

Se il Founder dispone del “Service Instance ID” da dashboard (Copy Service Instance ID) **diverso** da `687fe570…`, fornirlo come `G2B44_SSH_USER=…` nella stessa auth — senza nuovo audit.

---

## 8. STOP

- Preparazione completata.  
- **Nessuna** esecuzione remota.  
- Nessun altro ciclo di audit.  
- Prossimo passo: sola decisione Founder su G2B-44R.
