# REPORT — G2B-21 Remote Tunnel Execution

Data: 2026-12-04  
Esecuzione: 2026-12-04T15:52:42Z → 15:52:54Z (UTC)  
Launcher: `_g2b21e_launcher_lf.sh`  
Script diagnostico: `_g2b21_remote_tunnel_diag.py`

**Verdetto: PASS**  
Tunnel creato, listener locale verificato, cleanup completato.  
Autorizzazione G2B-21: **CONSUMATA** (questo STEP).  
G2B-22 / acquisizione MongoDB: **NON AUTORIZZATE · NON ESEGUITE**

---

## 1. Autorizzazione Founder e perimetro

Formula riconosciuta dallo script / launcher:

> OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21 — DIAGNOSI REMOTA E UN SOLO TENTATIVO DI CREAZIONE SSH TUNNEL RAILWAY PRODUCTION — NESSUNA QUERY, NESSUNA ACQUISIZIONE MONGODB

Perimetro effettivo: diagnosi remota + un solo `railway connect MongoDB --tunnel-only -P 27118` su **omnia-api / production**. Nessuna query, nessun aggregate, nessuna acquisizione.

GO Founder post-G2B-21E: veicolo esclusivo `_g2b21e_launcher_lf.sh` @ `69b0823a…`.

---

## 2. SHA-256 effettivi (pre/post)

| Artefatto | SHA-256 | Note |
|-----------|---------|------|
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` | = approvato G2B-21E |
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | = G2B-21C · non modificato |
| Runner V5.1.8 `/tmp` | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | invariato |
| Tunnel lib V5.1.8 `/tmp` | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | invariato |
| CLI Railway | `78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b` | pin OK |
| `g2b21_result.json` | `29e521db1dc9b70856b5af4375853a878c396308e410015e9fc12fd2daa87cbd` | evidenza runtime |

---

## 3. Verifica V5.1.8

Integrity verdict script: **PASS** (`runner_ok`, `tunnel_lib_ok`, `cli_ok`). Nessuna modifica a V5.1.8.

---

## 4. Identità Railway verificata

| Campo | Valore | Match |
|-------|--------|-------|
| Project | `omnia-api` / `1b31e62e-7ba7-4082-b643-72d221ee7fbe` | sì |
| Environment | `production` / `4d1606dc-6676-4b09-b088-7fececcd475b` | sì (`environment_id_match: true`) |
| Service | `MongoDB` / `687fe570-6b09-40e5-957e-7fac91f5c93e` | sì |
| mkOx presente | sì | **non selezionato** (`mkox_selected: false`) |

Auth: `railway whoami` rc=0 (email redacted).

---

## 5. Esito controllo chiave SSH

| Campo | Valore |
|-------|--------|
| Commento locale | `omnia-authb-wsl` |
| Status | **REGISTERED** |
| allow_tunnel | true |
| reason | `comment_in_registered_section` |
| keys add/remove | **non eseguiti** |

---

## 6. DNS / TCP relay

| Check | Esito |
|-------|-------|
| DNS `ssh.railway.com` | PASS (AF_INET, 3 addr) |
| TCP :22 | PASS (0.129s) |
| OpenSSH BatchMode probe | non eseguito (by design) |

---

## 7. Target progetto/ambiente/servizio

Confermato: **omnia-api / production / MongoDB / porta 27118**.  
Verdicts: project/environment/service/target = **PASS**.

---

## 8. Matrice gate

| Gate | Esito |
|------|-------|
| Integrity V5.1.8 + CLI | PASS |
| SSH preflight locale | PASS |
| Authentication (whoami) | PASS |
| SSH key REGISTERED | PASS |
| Relay DNS | PASS |
| Relay TCP | PASS |
| Project / env / service / target | PASS |
| Porta 27118 libera (pre) | PASS |
| Live arm + formula G2B-21 | PASS (via launcher) |
| Tentativo tunnel | **1** |

---

## 9. Prova di un solo tentativo

- `connection.attempts = 1`
- `connection.retry = false`
- Un solo comando `railway_connect_tunnel_only_ONCE` nel log comandi
- Launcher: `ATTEMPTS_MAX=1` · `RETRY=0` · una sola invocazione `python3`

---

## 10. Comando tunnel invocato

```
railway connect MongoDB \
  --project 1b31e62e-7ba7-4082-b643-72d221ee7fbe \
  --environment production \
  --tunnel-only \
  -P 27118
```

(binario pinato ELF Railway CLI; nessun token stampato)

---

## 11. Exit code e diagnostica sanificata

| Voce | Valore |
|------|--------|
| Exit launcher / script | **0** |
| Overall | **PASS** |
| Tunnel verdict | **PASS** |
| rc processo connect | **-15** (SIGTERM da cleanup intenzionale post-verifica) |
| elapsed connect | 3.261s |
| classification | null (nessun pattern errore CLI classificato) |

Stderr sanificato (post-ready / teardown):

```
Using SSH key from file /home/omnia/.ssh/id_ed25519.pub: omnia-authb-wsl
ssh_askpass: exec(/usr/bin/ssh-askpass): No such file or directory
channel 1: open failed: connect failed: port forwarding rides your dev.new session: run ssh -L ... dev.new with a shell or command, not -N
Connection to ssh.railway.com closed by remote host.
```

Interpretazione: il listener locale e il TCP su 27118 risultavano pronti **prima** del cleanup; il rc -15 e la chiusura remota coincidono con `killpg` dopo verifica. Nessun secret/URI in output (`secrets: PASS`, `mongodb_uri_hits: 0`).

---

## 12. Verifica listener

| Check | Esito |
|-------|--------|
| listener_ready | **true** |
| tcp_ready | **true** |
| owned_pid / pgid | 80 / 80 |
| local_port | 27118 |

---

## 13. Cleanup e terminazione

| Check | Esito |
|-------|--------|
| cleanup.cleaned | **true** |
| cleanup.reason | `terminated` |
| tunnel_left_open | **false** |
| Porta 27118 post-run | **FREE** |

---

## 14. MongoDB ops / acquisizione

| Operazione | Eseguita |
|------------|----------|
| mongosh | **no** (`mongosh_invoked: false`) |
| query | **no** |
| load(agg) / aggregate | **no** |
| acquire / dump / export | **no** |
| verdicts mongo_ops / acquire | `PASS_NONE` / `PASS_NONE` |

---

## 15. Hash di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §15 (LF): `8a09b039b6735f639c03eacfa3079e1e5d715b70eacbd150dfd689d10ef2660f`

Artefatto runtime: `g2b21_result.json` → `29e521db1dc9b70856b5af4375853a878c396308e410015e9fc12fd2daa87cbd`

---

## 16. Matrice test / evidenza / verdetto

| ID | Controllo | Evidenza | Verdetto |
|----|-----------|----------|----------|
| E1 | Launcher SHA approvato | `69b0823a…` | **PASS** |
| E2 | Diag invariato | `447e50ac…` | **PASS** |
| E3 | Target Production | identity JSON | **PASS** |
| E4 | Key gate REGISTERED | keys_state | **PASS** |
| E5 | Un solo tentativo | attempts=1, retry=false | **PASS** |
| E6 | Listener + TCP 27118 | connection | **PASS** |
| E7 | Cleanup | cleaned + port FREE | **PASS** |
| E8 | Zero Mongo ops | mongosh/query/acquire false | **PASS** |
| E9 | Overall script | PASS / exit 0 | **PASS** |

---

## 17. STOP

Nessun secondo tentativo. Nessuna query. Nessuna acquisizione. Nessun G2B-22.  
Per qualsiasi fase successiva serve **nuova** autorizzazione Founder.
