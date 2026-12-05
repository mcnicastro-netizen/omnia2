# REPORT — G2B-41A Pre-esecuzione ispezione script temporaneo

Data: 2026-12-05  
Mandato: **sola lettura** · **nessuna** esecuzione · **nessuna** import/compile runtime · **nessuna** Railway/SSH/Mongo  
Autorizzazione G2B-41: **NON CONSUMATA**

## Verdetto

**PASS_WITH_LIMITATIONS**

Lo script ispezionato, **nel testo**, rispetta i sei criteri di accettazione G2B-41A per un tentativo di sola connettività.  
Limitazioni: dipende da `_g2b22_acquire_once.py` caricato come libreria (gate G2B-39, **senza** chiamare `main`); CLI Railway è binario non ispezionabile oltre argv; lo script vive fuori dal repo SoT.

**Non** eseguito. **Non** approvazione automatica all’esecuzione: resta decisione Founder.

---

## 1. Percorso e SHA-256

| Voce | Valore |
|------|--------|
| Percorso | `C:\Users\acer\AppData\Local\Temp\g2b41_connectivity_once.py` |
| Path WSL | `/mnt/c/Users/acer/AppData/Local/Temp/g2b41_connectivity_once.py` |
| SHA-256 | `8e8a56613dfc3e1ac0ade9a6f4c148ddbac85fa0f72ef6ac0e999fbcddc35a2d` |
| Righe | 407 |
| Esecuzione in G2B-41A | **nessuna** |

---

## 2. Dipendenze richiamate (ispezionate staticamente)

| Dipendenza | Uso nello script | Ispezionabilità |
|------------|------------------|-----------------|
| `_g2b22_acquire_once.py` | `load_acq()` → `importlib` + `exec_module`; usa solo `port_listening`, `pre_mongosh_tunnel_gate`, `listener_snapshot` | **Sì** (sorgente staging); `main()` **non** invocato nel testo |
| `railway` CLI (path fnm) | `service list`, `variables`, `connect … --tunnel-only` | argv sì; binario proprietario |
| `mongosh` | un solo `subprocess.run` | argv sì |
| `ss` | `port_busy()` | sì |
| `_g2b22_run_once.sh` | **non** richiamato | — |
| `_g2b22_agg_ro.js` | **non** richiamato | — |
| `main()` di acquire | **non** chiamato | — |

**Fatto:** `load_acq()` carica l’intero modulo acquire (definizioni), non il percorso acquisizione.  
**Fatto:** nessun `load(` AGG, nessun `run_once`, nessun retry loop di tunnel/mongosh.

---

## 3. Target / porta / tentativi (vs auth G2B-41)

| Requisito auth | Nello script | Match |
|----------------|--------------|-------|
| project omnia-api | `PROJECT_ID=1b31e62e…`, `PROJECT_NAME=omnia-api` | sì (costanti + `service list --project`) |
| environment production | `ENV_NAME=production`, `ENV_ID=4d1606dc…` (costante; list usa nome env) | sì |
| service MongoDB | `MONGO_NAME=MongoDB`, check `id==687fe570…` | sì |
| non mkOx | `mkox_selected: False`; connect argv = `MongoDB` | sì |
| porta 27118 | `LOCAL_PORT=27118`, `-P 27118` | sì |
| un solo tunnel | un `Popen`; `attempts_tunnel: 1`; `retry: False` | sì |
| un solo mongosh | un `subprocess.run`; `attempts_mongosh: 1` | sì |

Gate identità: se `mongo_id_match` falso → STOP senza tunnel (L192–197).

---

## 4. Mongosh — comandi effettivi

Argv previsto (L343–348):

```text
mongosh <uri> --norc --quiet --eval quit(0)
```

| Aspetto | Valutazione |
|---------|-------------|
| `--norc` | evita `.mongoshrc.js` |
| `--eval quit(0)` | exit **client-side** dopo connect; **nessun** find/aggregate/count/stats/`runCommand`/`hello` esplicito nel testo |
| Handshake wire | inevitabile alla connessione (ammesso da G2B-41 come “handshake iniziale”) |
| Query applicative | **assenti** nel testo |

---

## 5. Railway / tunnel / processi

| Fase | Comando / azione | Retry |
|------|------------------|-------|
| Identity | `railway service list --project … --environment production --json` | no |
| Creds | `railway variables … --service MongoDB --json` (valori non loggati; scrub URI) | no |
| Tunnel | `railway connect MongoDB … --tunnel-only -P 27118` | **uno** |
| Wait | loop ≤25s su `port_listening` (ss via acquire) | no secondo connect |
| Gate | `pre_mongosh_tunnel_gate` ×2 (gate + recheck) | fail → no mongosh |
| Cleanup | `kill_tree` = `killpg` SIGTERM/SIGKILL; anche `finally` | no nuovo tunnel |

---

## 6. Cleanup e porta

| Percorso | Cleanup tunnel | Verifica porta |
|----------|----------------|----------------|
| TUNNEL_NOT_READY | `kill_tree` + result | no check esplicito post (processo terminato) |
| Gate/recheck FAIL | `kill_tree` + result | idem |
| Dopo mongosh | snapshot → `kill_tree` → `sleep 0.3` → `port_busy()` → `port_27118_free_after` | **sì** |
| `finally` | se `proc` ancora vivo → `kill_tree` | rete di sicurezza |

PASS di overall richiede anche `port` libera e `cleanup.cleaned` (L376–378).

---

## 7. Criteri di accettazione G2B-41A

| # | Criterio | Esito |
|---|----------|-------|
| 1 | Identità target verificata | **PASS** (service id MongoDB; mkOx non selezionato) |
| 2 | Un solo tunnel | **PASS** |
| 3 | Un solo mongosh senza query applicative | **PASS** (testo; handshake wire implicito) |
| 4 | Zero retry | **PASS** |
| 5 | Cleanup + verifica porta anche su errore | **PASS** con nota: verifica `ss` esplicita soprattutto sul path post-mongosh; fail pre-mongosh usano kill + finally |
| 6 | Nessuna operazione oltre auth | **PASS** (no acquire main, no AGG, no run_once) |

### Limitazioni (non FAIL automatico)

1. Script **fuori** da `omnia2` (Temp Windows) — rischio procedurale/SoT.  
2. Carica **tutto** `_g2b22_acquire_once.py` come modulo (gate riusati; acquisizione non avviata nel testo).  
3. CLI `railway` non ispezionabile oltre argv.  
4. Nessun `railway list` per riaffermare il *nome* progetto (si usa ID fissato + service list).

---

## 8. Cosa **non** è stato fatto in G2B-41A

- Esecuzione dello script  
- `import` / `py_compile` / run  
- Tunnel, mongosh, Railway  
- Modifica/spostamento file  
- Consumo auth G2B-41  

---

## 9. Raccomandazione operativa (non eseguita)

Se Founder autorizza l’esecuzione: usare **questo** SHA `8e8a5661…` come pin dello script; rieseguire `sha256sum` pre-run; non usare runner G2B-22.

**STOP G2B-41A.** Auth G2B-41 ancora **non consumata**.
