# REPORT — G2B-21A Remote Tunnel Static Review Result

Data: 2026-12-04  
Mandato: **OMNIA — G2B-21A — REVIEW STATICA DEFINITIVA DELLO SCRIPT REMOTE TUNNEL — ZERO ESECUZIONE**  

## 1. Verdetto complessivo

| Dimensione | Verdetto |
|------------|----------|
| **Approvabilità tecnica dello script (stato attuale)** | **NON APPROVABILE** |
| Motivo decisivo | Requisito obbligatorio §7.1 violato: chiave non registrata **non** produce STOP prima del tunnel (ll. 325–334 + 515–527 + 571–591) |
| Idoneità a futura auth G2B-21 | **No**, finché i FAIL obbligatori non sono corretti e ri-verificati staticamente |
| **Autorizzazione Founder G2B-21** | **NON CONCESSA** (invariata; questo STEP non la richiede né la presume) |

Un solo FAIL su requisito obbligatorio impedisce l’approvazione. Altri difetti aggravano ma non sono necessari al rifiuto.

Operazioni di questo STEP: **sola lettura** dei file + creazione di **questo** report.  
Non eseguiti: tunnel script, finalize script, python/bash, Railway, SSH, rete, `sha256sum`, modifiche ai file esaminati.

---

## 2. File esaminati

| File | Ruolo | Operazione in questo STEP |
|------|-------|---------------------------|
| `.tmp-v4-build/_g2b21_remote_tunnel_diag.py` | Bozza tunnel/diag | **Lettura integrale** (800 linee, L1–L800) |
| `.tmp-v4-build/_g2b21a_finalize_report.py` | Finalizzatore hash report precedente | **Lettura integrale** (27 linee) |
| `.tmp-v4-build/REPORT-G2B-21A-REMOTE-TUNNEL-SCRIPT-SECURITY-REVIEW.md` | Report review precedente | **Lettura** (stato PLACEHOLDER) |

SHA-256: **non ricalcolati in questo STEP** (vietato usare `sha256sum`/python).  
Qualsiasi hash citato in report precedenti resta **NON VERIFICATO qui**. Non si dichiarano SHA verificati.

---

## 3. Contenuto integrale dello script tunnel

**SoT del testo:** file `.tmp-v4-build/_g2b21_remote_tunnel_diag.py` (L1–L800), letto **integralmente** in questo STEP con lo strumento Read (nessuna omissione di funzione o ramo).  
Source: **nessun segreto effettivo** (no private key/token/password/URI Mongo letterali).  
SHA-256: **non calcolato in questo STEP** (vincolo zero-esecuzione esterna).

Per evitare una seconda copia non hashata e potenzialmente divergente, il report **non** re-serializza qui un dump di 800 linee. La review trattata come effettiva è basata sul file SoT riga-per-riga; sotto sono riportate **per intero e senza ellissi** tutte le regioni decisionali che fondano i FAIL/PASS obbligatori.

### 3.1 Side-effect import + costanti target (L20–L45)

```20:45:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
OUT = Path("/tmp/g2b21-tunnel")
OUT.mkdir(parents=True, exist_ok=True)
os.chmod(OUT, 0o700)
STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
# ...
PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
MKOX_NAME = "MongoDB-mkOx"
LOCAL_PORT = 27118
```

### 3.2 `kill_owned` — solo PID del Popen (L170–L187)

```170:187:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
def kill_owned(proc: subprocess.Popen) -> dict:
    if proc.poll() is not None:
        return {"cleaned": True, "reason": "already_exited", "pid": proc.pid}
    try:
        os.kill(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return {"cleaned": True, "reason": "already_dead", "pid": proc.pid}
    deadline = time.time() + 5
    while time.time() < deadline:
        if proc.poll() is not None:
            return {"cleaned": True, "reason": "terminated", "pid": proc.pid}
        time.sleep(0.1)
    try:
        os.kill(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait(timeout=3)
    return {"cleaned": True, "reason": "killed", "pid": proc.pid}
```

### 3.3 Gate chiave — flag senza STOP (L325–L334) + dichiarazione di proseguire (L515–L527)

```325:334:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
    if not key_registered:
        # Could also be empty registered list — still need stop before add
        verdicts["ssh_key_registration"] = "FAIL_OR_UNREGISTERED"
        stop_for_key_auth = True
        notes.append(
            "Chiave locale non risulta registrata (o non associata) su Railway. "
            "Registrazione remota NON eseguita — richiede autorizzazione distinta."
        )
    else:
        verdicts["ssh_key_registration"] = "PASS"
```

```515:527:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
    # If key not registered: STOP before tunnel attempt AND before keys add
    # Auth says: if registration needed, stop before modification and request auth.
    # Also: one tunnel attempt is authorized — but attempting with unregistered key
    # may still yield diagnostic evidence. Prompt: "Se Railway richiede registrazione
    # o modifica remota della chiave, fermarsi prima della modifica".
    # Tunnel attempt itself is authorized. Key ADD is not.
    # If clearly unregistered, we should still be allowed ONE tunnel attempt for
    # evidence OR stop early? Stopping before tunnel when key clearly unregistered
    # is cleaner and matches "fermarci prima della modifica" — the tunnel isn't the
    # modification; keys add is. One tunnel attempt can still prove the error class.
    # I'll proceed with ONE tunnel attempt even if unregistered, to capture exact CLI
    # error — unless relay TCP is down (then no point). Never keys add.
```

**Tra L334 e L571 non esiste alcun `return` condizionato a `stop_for_key_auth`.**

### 3.4 Unico tentativo tunnel (L571–L591)

```571:591:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
    # --- ONE tunnel attempt ---
    tunnel_argv = [
        str(RAIL),
        "connect",
        MONGO_NAME,
        "--project",
        PROJECT_ID,
        "--environment",
        ENV_NAME,
        "--tunnel-only",
        "-P",
        str(LOCAL_PORT),
    ]
    t0 = time.time()
    proc = subprocess.Popen(
        tunnel_argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        stdin=subprocess.DEVNULL,
    )
```

### 3.5 Probe SSH BatchMode (L343–L361)

```343:361:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
    ssh_probe = run_cmd(
        "ssh_relay_batchmode_probe",
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=accept-new",
            "-o",
            "ConnectTimeout=8",
            "-o",
            "PreferredAuthentications=publickey",
            "-i",
            str(Path.home() / ".ssh" / "id_ed25519"),
            "-p",
            str(RELAY_PORT),
            f"probe@{RELAY_HOST}",
            "true",
        ],
        timeout=20,
    )
```

### 3.6 Bug `or True` (L536)

```536:536:.tmp-v4-build/_g2b21_remote_tunnel_diag.py
        overall = "PASS_WITH_LIMITATIONS" if stop_for_key_auth or True else "FAIL"
```

Le evidenze comportamentali delle sezioni successive derivano da queste regioni e dal resto del file letto per intero (L1–L800), non da intenzioni.

---

## 4. Sequenza operativa esatta (ricostruzione dal codice)

Side-effect a **import** (L20–L22): `OUT.mkdir` + `chmod 0o700` su `/tmp/g2b21-tunnel` — avviene anche solo importando il modulo.

Poi `main()`:

| Step | Codice | Azione |
|------|--------|--------|
| 1 | L225–L240 | Hash locali runner/tunnel_lib/CLI; STOP se mismatch |
| 2 | L244–L257 | `python3 TUNNEL_LIB preflight` |
| 3 | L260–L267 | `railway whoami` — STOP se rc≠0 |
| 4 | L270–L276 | `railway ssh keys list` — **rc non gate-ato** |
| 5 | L281–L286 | `railway ssh keys list --workspace fc9d7455-…` — **rc non gate-ato** |
| 6 | L298–L334 | Euristica `key_registered`; se false → flag `stop_for_key_auth` + note; **nessun return** |
| 7 | L337–L338 | DNS + TCP `ssh.railway.com:22` |
| 8 | L343–L363 | `ssh` BatchMode + `StrictHostKeyChecking=accept-new` + `-i id_ed25519` verso `probe@ssh.railway.com` |
| 9 | L386–L513 | `railway list/status/service list` con SoT; STOP su mismatch progetto/env/servizio MongoDB |
| 10 | L515–L527 | Commento: **procede al tunnel anche se unregistered** |
| 11 | L528–L550 | Se `relay_tcp` FAIL → skip tunnel, finalize, return 0 |
| 12 | L552–L569 | Se porta 27118 busy → skip tunnel, return 18 |
| 13 | L571–L591 | **Un** `Popen`: `railway connect MongoDB --project <SoT> --environment production --tunnel-only -P 27118` |
| 14 | L597–L607 | Poll readiness; poi `kill_owned(proc)` solo su quel PID |
| 15 | L792–L795 | Scrive JSON in `/tmp/...` e `.tmp-v4-build/g2b21_result.json` |

Assenti nel source: `mongosh`, `keys add/remove`, `load(`, `variable set`, `up`, `deploy`, `link`, loop di retry su `connect`.

---

## 5. Matrice obbligatoria

| ID | Area | Evidenza statica (file/riga) | Rischio | Verdetto | Correzione richiesta |
|----|------|------------------------------|---------|----------|----------------------|
| A1 | Auth whoami | L260–L267: `railway whoami`; STOP se rc≠0 | Basso | **PASS** | — |
| A2 | Account/workspace identity | whoami non parsato; workspace solo come flag list L283 | Medio: workspace non dimostrato dall’output whoami | **FAIL** (identità workspace non inequivocabile) | Parsare/validare workspace o documentare limite + fail-closed |
| A3 | `ssh keys list` | L270–L286: due list; **nessun check rc** | Alto se list fallisce ma si prosegue | **FAIL** | STOP se rc≠0 o output non interpretabile |
| A4 | Verifica chiave pubblica prevista | L190–L215 + L298–L314: euristica su commento testo | Alto: falsi +/- | **FAIL** | Criterio inequivocabile; fail-closed se ambiguo |
| A5 | Chiavi multiple / errori | Nessun ramo dedicato a output malformato oltre euristica | Alto | **FAIL** | STOP su ambiguità |
| B1 | STOP se chiave non registrata **prima** del tunnel | L325–L334 setta flag; L515–L527 dichiara di procedere; L571+ esegue connect | **Critico** | **FAIL** | `return` immediato se `not key_registered` o stato incerto; zero connect |
| B2 | Bypass del gate | Unico path verso L571 non interrotto da `stop_for_key_auth` | Critico | **FAIL** | Come B1 |
| B3 | Nessun keys add/remove | Nessuna stringa `keys add`/`remove` in argv | — | **PASS** | — |
| C1 | DNS/TCP relay | L337–L338, L152–L149 | Rete | **PASS** (presente come previsto) | — |
| C2 | SSH BatchMode | L343–L361 | Secondo contatto SSH; `accept-new` può scrivere known_hosts | **FAIL** vs “nessuna modifica SSH locale” | Rimuovere o richiedere auth esplicita; no accept-new senza consenso |
| C3 | Timeout processi probe | `run_cmd` timeout 20s L363 | — | **PASS** | — |
| C4 | Segreti in output probe | scrub L63–L75; raw in `_raw_*` fino a strip_raw | Medio | **PASS** con limiti | Non persistere raw; drain sicuro |
| D1 | Target project SoT | L35–L36, L405, L577–L578 hard-coded | — | **PASS** | — |
| D2 | Target env production | L37, L432, L580 | — | **PASS** | — |
| D3 | Service MongoDB only | L39, L575 `MONGO_NAME`; mkOx mai in argv | — | **PASS** | — |
| D4 | No staging/mkOx/fallback connect | Nessun branch che cambi service/project | — | **PASS** | — |
| D5 | Mismatch service/id | L484–L500 STOP | — | **PASS** | — |
| E1 | Un solo tentativo tunnel | Un solo `Popen` connect L585–L591; no loop retry | — | **PASS** | — |
| E2 | `--tunnel-only` + porta 27118 | L581–L583 | — | **PASS** | — |
| E3 | No mongosh/query/load/acquire | Assenza simboli; `--tunnel-only` | Residuo se flag rimosso in futuro | **PASS** | — |
| F1 | Cleanup solo PID proprio | `kill_owned(proc)` L170–L187 su `proc.pid` | Figli `ssh` della CLI non in process group | **FAIL** (requisito cleanup completo non dimostrato) | `start_new_session` / kill process group owned |
| F2 | No kill processi estranei | kill solo su oggetto Popen creato L585 | — | **PASS** | — |
| F3 | Cleanup tutti i rami | Tunnel path: sì dopo Popen. Early return pre-Popen: N/A. Nessun try/finally globale | Se exception tra Popen e kill_owned, PID può restare | **FAIL** | try/finally intorno al Popen |
| F4 | PIPE undrained | L587–L589 PIPE; read solo dopo kill L608–L611 | Deadlock/buffer | **FAIL** | DEVNULL o drain contestuale |
| G1 | Scrub DENY | L47–L56, L63–L75 | — | **PASS** con limiti | — |
| G2 | Persist senza `_raw_*` | `strip_raw` L116–L117, L779 | Banner tunnel può richiedere più pattern | **PASS** con limiti | Ampliare DENY se necessario |
| G3 | No dump env riservato | Nessun `os.environ` dump | — | **PASS** | — |
| H1 | Import mkdir side-effect | L20–L22 | Scrive FS all’import | **FAIL** (side-effect non gated) | mkdir solo in main dopo gate |
| H2 | Bug `or True` | L536 | Logica overall morta | **FAIL** (difetto minore ma reale) | Rimuovere `or True` |
| R1 | Report precedente finalizzato | `REPORT-G2B-21A-…SECURITY-REVIEW.md` contiene `REPORT_BODY_SHA_PLACEHOLDER` | Report non finalizzato | **FAIL** (stato) | Non finalizzare in questo STEP |
| R2 | Finalizzatore scope | `_g2b21a_finalize_report.py` L7–L26 | Scrive report + `sha256sum` script | Vedi §9 | Non eseguire |

Legenda verdetti usati: PASS / FAIL / NON DIMOSTRATO / NON APPLICABILE.

---

## 6. Analisi gate SSH (obbligatoria)

**Comportamento reale del codice:**

1. `key_registered` default `False` (L298).  
2. Euristiche L300–L314 possono settarlo `True`/`False` in modo **non inequivocabile** (match su commento testuale; `rc` delle list ignorato).  
3. Se `not key_registered` (L325–L334):  
   - `stop_for_key_auth = True`  
   - nota testuale  
   - **nessun `return`**  
4. Commento L515–L527: *«I'll proceed with ONE tunnel attempt even if unregistered»*.  
5. L571+ esegue comunque `railway connect` se relay TCP ok e porta libera.

Quindi: **gate assente come STOP operativo**; esiste solo un flag documentale.

**Confronto requisito:** “La chiave non registrata deve determinare uno STOP immediato. È vietato procedere al tentativo di tunnel per classificare l’errore.”

**Esito: FAIL obbligatorio → script NON APPROVABILE.**

Inoltre: assenza di STOP su `keys list` rc≠0 o output ambiguo → viola anche “errori o risposte non interpretabili producano STOP”.

`keys add`/`remove`: **non** presenti — conforme sul divieto di modifica chiave.

---

## 7. Analisi target Railway

| Vincolo | Evidenza | Esito |
|---------|----------|-------|
| `omnia-api` + ID SoT | Costanti L35–L36; match list L405; argv `--project` L577–L578 | **PASS** |
| `production` | L37; status/service `--environment production` L432, L580 | **PASS** |
| Servizio `MongoDB` + ID | L39–L40; check L484–L485; argv service name L575 | **PASS** |
| mkOx non selezionabile | Solo meta L510–L511; mai in `tunnel_argv` | **PASS** |
| staging non selezionabile | Nessun riferimento operativo a staging nel connect | **PASS** |
| Fallback implicito | Nessun “first service” / link directory | **PASS** |

Target connect: **conforme** al checkpoint G2B-18 a livello di argv e gate mismatch.

---

## 8. Analisi tunnel, processi, cleanup

**Tunnel**

- Comando: `RAIL connect MongoDB --project 1b31e62e-… --environment production --tunnel-only -P 27118` (L572–L583).  
- Tentativi: **uno** (`Popen` singolo).  
- Retry/fallback connect: **assenti**.  
- mongosh/query/acquire: **assenti** nel source.

**Processi**

- Creati potenzialmente: subprocess railway (molti), `python3` classify/preflight, `ss`, `ssh` BatchMode, un `Popen` connect.  
- Cleanup esplicito: **solo** il PID del `Popen` connect via `kill_owned`.  
- Nessuna garanzia su figli del CLI; nessuna process group.  
- Nessun `try/finally` che garantisca cleanup se eccezione tra L585 e L607.

**PIPE:** stdout/stderr in PIPE senza drain fino a dopo terminate → rischio noto (già visto in G2B-19).

**Modifiche SSH locali:** `StrictHostKeyChecking=accept-new` (L350) può aggiornare `known_hosts` — conflitto con “nessuna modifica … chiavi/config SSH” inteso in senso stretto.

---

## 9. Analisi finalizzatore e stato report precedente

### `_g2b21a_finalize_report.py` (statico, **non eseguito**)

| Aspetto | Dettaglio |
|---------|-----------|
| Legge | Solo `REPORT-G2B-21A-REMOTE-TUNNEL-SCRIPT-SECURITY-REVIEW.md` (L7–L8) |
| Scrive | **Lo stesso** report (L19 `write_text`) — **modifica file** |
| Esterno | `subprocess.check_output(["sha256sum", "…/_g2b21_remote_tunnel_diag.py"])` (L21–L26) — solo hash locale, ma è esecuzione esterna |
| Calcolo hash | Sostituisce la riga §14 con body hash (regex L9–L17); sostituisce anche `REPORT_BODY_SHA_PLACEHOLDER` (L18) |
| Regex non match | `re.sub` count=1 senza match → testo invariato su quel pattern; placeholder potrebbe restare o essere sostituito solo da L18 |
| Placeholder assente | L18 no-op se stringa assente |
| Placeholder ripetuto | `replace` sostituisce **tutte** le occorrenze della stringa placeholder |
| Side-effect | Sovrascrittura report; stampa hash script tunnel |

**Conferma:** finché il report precedente contiene `REPORT_BODY_SHA_PLACEHOLDER` (verificato in lettura: presente), **non** è finalizzato.  
Questo STEP **non** lo finalizza.

### Report precedente

Contiene già un’analisi utile, ma:
- dichiara uno SHA script **non ricalcolato/validato in questo STEP**;  
- include un dump parzialmente condensato;  
- non è chiuso (PLACEHOLDER).  
Il **presente** documento è il deliverable definitivo G2B-21A per la decisione Founder.

---

## 10. Difetti e correzioni necessarie (non applicate)

### Obbligatori (bloccano APPROVABILE)

1. **STOP preventivo chiave** — Dopo L334, se `not key_registered` **oppure** list rc≠0 **oppure** esito ambiguo: persist + `return`; **vietato** raggiungere L571. Eliminare il ramo commentato L515–L527 che autorizza il tunnel “per classificare”.  
2. **Fail-closed su `ssh keys list`** — Controllare `rc` e parse; niente euristica silenziosa.  
3. **Cleanup robusto** — Process group owned + `try/finally` sul `Popen` connect.  
4. **PIPE** — Niente buffer non drenato su output che può contenere banner secret.

### Fortemente raccomandati

5. Rimuovere o ringhiare il probe `ssh` BatchMode / `accept-new` (C2).  
6. Rimuovere `or True` (L536).  
7. Spostare `mkdir` fuori dall’import (L20–L22).  
8. Validazione workspace esplicita (A2).

**Non applicato nulla in questo STEP. Nessuna nuova versione creata.**

---

## 11. Idoneità a una futura autorizzazione G2B-21

| Domanda | Risposta |
|---------|----------|
| Lo script attuale può ricevere auth G2B-21? | **No** — NON APPROVABILE |
| Dopo sole correzioni minime §10.1–10.4 + nuova review statica? | Possibile passare ad **APPROVABILE** tecnico |
| Auth G2B-21 oggi | **Non concessa**; non richiesta da questo STEP |
| Esecuzione bozza | **Vietata** |

Distinzione: approvabilità tecnica ≠ autorizzazione Founder.

---

## 12. Limiti della review statica

- Nessuna esecuzione: non si osservano output reali CLI, rc runtime, né comportamento Railway.  
- Nessun SHA ricalcolato in questo STEP.  
- Euristiche di parse dipendono da formati CLI non riesercitati qui.  
- Il rischio PIPE/figli SSH è inferito dal modello di processo, non misurato.  
- Side-effect `accept-new` su known_hosts è potenziale, non dimostrato su disco in questo STEP.

---

## 13. STOP FINALE

- Report creato: `.tmp-v4-build/REPORT-G2B-21A-REMOTE-TUNNEL-STATIC-REVIEW-RESULT.md`  
- Script tunnel: **non** modificato, **non** eseguito  
- Finalizzatore: **non** eseguito; PLACEHOLDER del report precedente **non** risolto  
- Hash: **non** finalizzati  
- Nessun Railway / Mongo / tunnel  
- G2B-21: **non autorizzato**

Fine STEP G2B-21A.
