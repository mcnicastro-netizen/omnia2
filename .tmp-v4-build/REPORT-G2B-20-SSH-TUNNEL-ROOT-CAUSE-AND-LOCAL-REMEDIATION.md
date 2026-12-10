# REPORT — G2B-20 SSH Tunnel Root Cause and Local Remediation

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-20 — DIAGNOSI E CORREZIONE LOCALE SSH TUNNEL — NESSUN ACCESSO REMOTO, NESSUNA ACQUISIZIONE PRODUCTION**  
Verdetto step: **PASS CON LIMITAZIONI**  
Accesso remoto Railway / tunnel reale / MongoDB / acquisizione: **NON ESEGUITI**

---

## 1. Sintomo originale (G2B-19)

```text
railway connect MongoDB --project … --environment production --tunnel-only -P 27118
→ rc=1 · elapsed≈11.76s
stderr:
  Using SSH key from file …/id_ed25519.pub: omnia-authb-wsl
  Timed out waiting for the SSH tunnel to become ready on 127.0.0.1
```

| Osservazione G2B-19 | Valore |
|---------------------|--------|
| Listener locale `:27118` | assente |
| TCP `127.0.0.1:27118` | fallito |
| mongosh | non invocato |
| Harness wait budget | 45s |
| Processo | exit autonomo CLI (non kill prematuro) |

---

## 2. Diagnosi differenziale

| Ipotesi | Esito | Evidenza |
|---------|-------|----------|
| A. Tunnel creato ma non rilevato dal harness | **Esclusa** | CLI exit rc=1 con messaggio ready-timeout; nessuna porta in ascolto |
| B. Kill prematuro del processo da G2B-19 | **Esclusa** | elapsed 11.76s ≪ wait 45s; messaggio emesso dalla CLI |
| C. Porta locale occupata | **Esclusa** | precheck G2B-19 + ridagnosi G2B-20: `:27118` libera |
| D. `ssh` / OpenSSH assente | **Esclusa** | `/usr/bin/ssh` OpenSSH_8.9p1 presente |
| E. Chiave locale assente / permessi errati | **Esclusa** | `id_ed25519` mode `600`, `.pub` comment `omnia-authb-wsl` |
| F. Target errato / mkOx selezionato | **Esclusa** | G2B-19 identity PASS su SoT MongoDB |
| G. Timeout harness troppo basso che maschera un tunnel lento | **Esclusa** come causa: la CLI ha fallito da sola ~12s |
| H. Tunnel **non creato** — readiness CLI fallita sul forward SSH | **Dimostrata (classe)** | stringa CLI esatta `Timed out waiting for the SSH tunnel to become ready on 127.0.0.1` |
| I. Chiave non registrata su Railway / relay `ssh.railway.com` / rete esterna | **Non dimostrabile qui** | richiederebbe `railway ssh keys*` o probe remoto — **vietati** in G2B-20 |

Classificazione stderr G2B-19 (pattern da ELF CLI 5.77.1, analisi locale):

| Pattern | Hit |
|---------|-----|
| `CLI_TUNNEL_READY_TIMEOUT` | **HIT** |
| `KEY_NOT_REGISTERED` / `SSH_AUTH_FAILED` / `SSH_HOST_UNREACHABLE` / … | miss |

Sottoclasse: **`tunnel_never_created_listener_absent`**.

---

## 3. Causa radice dimostrata

**Causa radice (dimostrata):** il client Railway CLI 5.77.1, nel path `--tunnel-only` (che implica SSH), ha tentato di portare su un forward locale e ha **fallito la propria readiness**: nessun listener su `127.0.0.1`, exit 1, messaggio `Timed out waiting for the SSH tunnel to become ready`.

Non è un falso negativo del detector G2B-19, né un difetto di binding della porta scelta, né assenza del binario `ssh` o della keypair locale.

**Perché il relay SSH non ha completato il tunnel** (registrazione chiave lato account, raggiungibilità `ssh.railway.com`, policy workspace, ecc.) **non è dimostrabile** senza comandi/network Railway — ed è il **blocker esterno residuo**.

---

## 4. Cause escluse e non dimostrate

### Escluse (evidenza locale)
- detector “sordo” su tunnel funzionante  
- kill prematuro harness  
- porta busy  
- dipendenze SSH/key/perms mancanti  
- target ambigua  

### Non dimostrate (fuori perimetro G2B-20)
- stato registrazione chiave `omnia-authb-wsl` su Railway (`railway ssh keys list/add`)  
- connettività verso `ssh.railway.com`  
- salute del servizio SSH Railway / ACL account  
- necessità di TCP proxy pubblico (`--no-ssh`) — MongoDB Production aveva `url: null` in G2B-18, quindi SSH è il path previsto

Nota: Auth A (2026-12-01) aveva usato con successo lo stesso schema `--tunnel-only`; ciò rafforza l’ipotesi di **condizione esterna/regressione di canale**, non di assenza tool locali.

---

## 5. Difetti locali identificati e corretti

Anche se non sono la causa del timeout CLI, il percorso operativo aveva gap locali:

1. Nessun preflight SSH/key prima del connect.  
2. Nessuna classificazione strutturata degli errori CLI.  
3. Nessun controller tunnel con lifecycle/readiness/cleanup ownership.  
4. Piano connect V5.1.7 senza variante `--tunnel-only` per verify RO.  
5. `REMOTE_CONNECT_BLOCKED` senza gemello `TUNNEL_EXEC_BLOCKED`.  
6. Rischio PIPE buffering nel harness ad hoc G2B-19 (non nel runner).

**Correzione:** nuovo pacchetto **V5.1.8** (V5.1.7 immutato).

---

## 6. Correzioni implementate (V5.1.8)

| Componente | Ruolo |
|------------|--------|
| `g2b_mongo_ro_tunnel_lib_v5_1_8.py` | Preflight SSH · classify · plan `--tunnel-only` · mock lifecycle · cleanup solo PID owned · scrub |
| `g2b_mongo_ro_live_exec_lib_v5_1_8.py` | Piano connect esteso con `railway_tunnel_only` |
| `g2b_mongo_ro_run_v5_1_8.sh` | Preflight SSH · mock tunnel backend · `TUNNEL_EXEC_BLOCKED` · preserva gate V5.1.7 |
| `g2b_mongo_ro_validate_g2b20.py` | Suite isolata |

Proprietà del nuovo percorso:
- verifica preventiva dipendenze SSH  
- target non ambiguo (`MongoDB` only; mkOx → STOP)  
- readiness reale su listener/TCP (mock)  
- timeout default **20s** (motivato: > timeout interno CLI osservato ~12s, **non** un aumento per “sperare” il successo remoto)  
- cleanup SIGTERM/SIGKILL limitato ai PID avviati dal controller  
- fail-closed su target/stato ambiguo  
- logging sanificato  
- **nessuna** exec reale `railway connect` in questo STEP (`TUNNEL_EXEC_BLOCKED`)

---

## 7. SHA-256 artefatti

| Path | SHA-256 |
|------|---------|
| `/tmp/g2b_mongo_ro_run_v5_1_8.sh` | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` |
| `/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py` | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` |
| `/tmp/g2b_mongo_ro_live_exec_lib_v5_1_8.py` | `5ddcad7e29db5690c863cb27043ac89c571cebfbb5eab2a66dc2e42bcdd377f3` |
| `/tmp/g2b_mongo_ro_validate_g2b20.py` | `f94df0bf0cb04fc7eb15ecf06d7e8a6cab1c7d1309ac3efc04b408f11b67611f` |
| `/tmp/g2b_mongo_ro_run_v5_1_7.sh` (preservato) | `3fa6390097cde986983d36b52722200ee40f87fec53fc52d1afb2b4e8ac78805` |
| Scrubber V5.1.4 (preservato) | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` |
| Railway ELF 5.77.1 (invariato, non rieseguito in rete) | `78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b` |

Copia staging: `.tmp-v4-build/` (stessi file).  
OUT suite: `/tmp/g2b-mongo-v5-1-8/` · TSV `g2b20_suite_results.tsv`

---

## 8. Matrice test / evidenza / verdetto

Suite: `python3 /tmp/g2b_mongo_ro_validate_g2b20.py`  
**29 PASS / 0 FAIL / exit 0**

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Tunnel avviato + readiness | mock `ok` listener+TCP | **PASS** |
| Timeout senza tunnel | mock `timeout` → `CLI_TUNNEL_READY_TIMEOUT` | **PASS** |
| Avviato ma listener assente | mock `no_listener` | **PASS** |
| Porta occupata | mock `port_busy` | **PASS** |
| Figlio exit prematuro | mock `child_exit` | **PASS** |
| Errore SSH | mock `ssh_error` classificato | **PASS** |
| Dipendenza assente | mock `dep_missing` | **PASS** |
| Target errato (mkOx) | `TARGET_MKOX_FORBIDDEN` | **PASS** |
| Output inatteso | `UNEXPECTED_OUTPUT` | **PASS** |
| Interrupt + cleanup | owned PID cleaned | **PASS** |
| PID estraneo non terminabile | `FOREIGN_PID_REFUSED` | **PASS** |
| Segreti in output | scrub, no URI persistito | **PASS** |
| Nessuna query/acquisizione | meta `mongosh/acquired/railway=no` | **PASS** |
| Classificazione G2B-19 | `CLI_TUNNEL_READY_TIMEOUT` | **PASS** |
| Preflight SSH locale | ok su host corrente | **PASS** |
| Runner mock tunnel | `LOCAL_PASS` | **PASS** |
| `TUNNEL_EXEC` reale | `STOP:TUNNEL_EXEC_BLOCKED` | **PASS** |
| Regressione V5.1.7 | hash invariato + `REMOTE_CONNECT_BLOCKED` | **PASS** |

---

## 9. Regressione V5.1.7

| Check | Esito |
|-------|-------|
| SHA runner V5.1.7 invariato | **PASS** |
| `G2B_REMOTE_CONNECT_EXEC=1` → `STOP:REMOTE_CONNECT_BLOCKED` | **PASS** |
| Helper V5.1.4 scrub SHA invariato | **PASS** |

---

## 10. Dipendenze esterne (residuo)

Per la successiva verifica reale del tunnel (STEP futuro autorizzato) restano **esterni** a questo STEP:

1. Confermare che la chiave `omnia-authb-wsl` sia **registrata** sull’account/workspace Railway (`railway ssh keys …`) — operazione remota, non eseguita.  
2. Verificare raggiungibilità del relay `ssh.railway.com` dall’host WSL.  
3. Solo dopo 1–2: un **singolo** tentativo `connect --tunnel-only` con controller V5.1.8, sotto nuova autorizzazione Founder.  
4. Solo dopo tunnel dimostrabile: eventuale G2B-19B / acquisizione (auth distinta).

---

## 11. Readiness per la successiva verifica reale

| Voce | Stato |
|------|-------|
| Pacchetto locale tunnel-aware V5.1.8 | **pronto** |
| Classificazione errori CLI | **pronta** |
| Preflight SSH locale | **pronto** (ok su questo host) |
| Exec tunnel reale | **bloccata** (`TUNNEL_EXEC_BLOCKED`) fino a nuova auth |
| Blocker esterno chiave/relay | **aperto** |
| Acquisizione MongoDB | **non armata** |

---

## 12. Conferma assenza accesso remoto

In G2B-20 **non** sono stati eseguiti:
- `railway connect` / tunnel reale  
- `railway whoami` / `list` / `status` / `ssh keys` (oltre `--help` locale già usato solo come lettura help)  
- mongosh · query · `load(agg)` · dump · acquire  
- scritture/modifiche remote · commit/push/deploy  

Diagnosi basata su: artefatti G2B-19, `--help` locale, `strings` sull’ELF CLI, filesystem SSH locale, suite mock.

---

## 13. Verdetto complessivo

**PASS CON LIMITAZIONI**

- Causa radice di classe **dimostrata** (`CLI_TUNNEL_READY_TIMEOUT` / tunnel non creato).  
- Difetti locali del percorso operativo **corretti e testati** (V5.1.8, 29/0).  
- Blocker **esterno** (registrazione chiave / relay Railway / rete verso `ssh.railway.com`) **non risolvibile** nel perimetro no-remote di G2B-20 — documentato.

---

## 14. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §14 (LF): `acd62c9fd13e107ab5fee823d4bb3b566495b4e93eed306d2e89762d12a73a20`

---

## 15. STOP FINALE

- Fermarsi.  
- Non tentare il tunnel reale.  
- Non avviare G2B-21.  
- Non acquisire MongoDB.  
- Attendere decisione Founder sul blocker esterno e sulla prossima autorizzazione circoscritta.
