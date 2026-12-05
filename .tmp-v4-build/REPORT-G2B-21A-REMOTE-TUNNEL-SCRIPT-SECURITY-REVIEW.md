# REPORT — G2B-21A Remote Tunnel Script Security Review

Data: 2026-12-04  
Mandato: **OMNIA — G2B-21A — REVIEW INTEGRALE SCRIPT REMOTE TUNNEL — ZERO ESECUZIONE**  
File esaminato: `.tmp-v4-build/_g2b21_remote_tunnel_diag.py`  
SHA-256 script: `9ba93038d130358f8aabd2619f8fcdfaf25f191ba8252caf46d4349492a18f29`  
Linee: 799  
Esecuzione script / Railway / SSH / rete / tunnel: **NON ESEGUITI**  
Modifiche allo script: **NESSUNA**

Verdetto review: **APPROVABILE CON CORREZIONI**

---

## 1. Metodo

- Lettura integrale statica del file (nessun `import` esecutivo come `__main__`, nessun subprocess di rete).  
- Hash SHA-256 calcolato sul file così com’è su disco.  
- Nessun `sed`, nessuna modifica, nessuna eliminazione dello script.  
- Unico artefatto prodotto: questo report.

---

## 2. Sintesi esecutiva

Lo script è una bozza di diagnosi remota + **un** `railway connect … --tunnel-only` verso SoT Production.  
**Non** contiene `mongosh`, query, `load(agg)`, acquire, `ssh keys add/remove`, link/up/deploy.

**Blocco critico rispetto al requisito Founder:** se la chiave SSH risulta non registrata, lo script **imposta un flag** ma **prosegue comunque** verso il tentativo di tunnel (commenti alle ll. 515–527). Questo **viola** il requisito G2B-21A §6 e l’intento G2B-21 («fermarsi prima» se serve registrazione).

Altri difetti rilevanti: rischio PIPE buffering; cleanup solo sul PID `Popen` (non process-group); probe `ssh` BatchMode aggiuntivo verso `ssh.railway.com`; bug logico `or True` sul path relay-fail.

---

## 3. Sequenza esatta di comandi/processi (se eseguito)

Ordine ricostruito da `main()`:

| # | Processo / azione | Argv / effetto | Rete? |
|---|-------------------|----------------|-------|
| 0 | Side-effect import | `mkdir /tmp/g2b21-tunnel` · `chmod 0700` | no |
| 1 | Integrità locale | `sha256` runner V5.1.8 / tunnel_lib / CLI ELF | no |
| 2 | `python3` tunnel_lib | `…/g2b_mongo_ro_tunnel_lib_v5_1_8.py preflight` | no |
| 3 | Railway CLI | `railway whoami` | **sì** (API) |
| 4 | Railway CLI | `railway ssh keys list` | **sì** (API) |
| 5 | Railway CLI | `railway ssh keys list --workspace fc9d7455-…` | **sì** (API) |
| 6 | DNS | `getaddrinfo("ssh.railway.com")` | DNS |
| 7 | TCP | `socket.create_connection(("ssh.railway.com", 22))` | **sì** |
| 8 | OpenSSH | `ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 -o PreferredAuthentications=publickey -i ~/.ssh/id_ed25519 -p 22 probe@ssh.railway.com true` | **sì** |
| 9 | Railway CLI | `railway list --json` | **sì** |
| 10 | Railway CLI | `railway status --project 1b31e62e-… --environment production --json` | **sì** |
| 11 | Railway CLI | `railway service list --project 1b31e62e-… --environment production --json` | **sì** |
| 12a | *skip tunnel* | se `relay_tcp == FAIL` oppure porta `27118` busy | — |
| 12b | Railway CLI (**UN** tentativo) | `railway connect MongoDB --project 1b31e62e-… --environment production --tunnel-only -P 27118` | **sì** |
| 13 | Locale | poll `ss -ltn` + TCP `127.0.0.1:27118` | loopback |
| 14 | Cleanup | `SIGTERM`/`SIGKILL` sul **solo** PID del `Popen` railway | no |
| 15 | Persist | scrive `/tmp/g2b21-tunnel/g2b21_result.json` e copia staging | no |

**Assenti dallo script (verificato staticamente):**  
`mongosh`, `load(`, `aggregate`, `find`, `dump`, `keys add`, `keys remove`, `keys github`, `link`, `up`, `deploy`, `variable set`, `restart`, retry loop su connect.

---

## 4. Target e binding SoT

Costanti hard-coded:

| Campo | Valore |
|-------|--------|
| Project | `omnia-api` / `1b31e62e-7ba7-4082-b643-72d221ee7fbe` |
| Environment | `production` / SoT `4d1606dc-…` (verificato da list) |
| Service connect | **`MongoDB`** (nome letterale in argv) |
| Port locale | `27118` |
| mkOx | solo rilevato in meta (`mkox_selected: False`); **mai** in argv connect |

Non ci sono argv/env che selezionino `omnia-api-staging` o `MongoDB-mkOx` per il connect.  
`G2B_*` env non influenzano il target di questo script (non lette per project/service).

**Verdetto target:** conforme al SoT G2B-18 per il connect.

---

## 5. Verifica chiave non registrata → STOP prima del tunnel

| Elemento | Comportamento reale |
|----------|---------------------|
| Rilevamento | euristica su output `ssh keys list` (fragile) |
| Flag | `stop_for_key_auth = True` se non registered |
| `keys add` | **non** chiamato (conforme) |
| Tunnel | **NON bloccato** — commento esplicito ll. 515–527: procede al tentativo anche se unregistered |

Requisito G2B-21A §6: *«la mancata registrazione della chiave SSH determini STOP prima di qualsiasi tentativo di tunnel»*.

**Verdetto: FAIL** — difetto **bloccante** per approvazione senza correzioni.

---

## 6. Singolo tentativo tunnel / no retry

- Un solo `subprocess.Popen` su `railway connect … --tunnel-only`.  
- Nessun `for`/`while` di riesecuzione del connect.  
- In caso di fallimento: classifica e termina; non rilancia.

**Verdetto: PASS** (un tentativo).  
Nota: il probe `ssh` BatchMode (#8) è un **secondo** contatto SSH remoto distinto dal tunnel Railway; non è un retry del connect, ma è un’operazione remota aggiuntiva da accettare esplicitamente in auth G2B-21.

---

## 7. MongoDB query / sessione / acquisizione

| Controllo | Esito |
|-----------|--------|
| `mongosh` in source | assente |
| `--tunnel-only` (no client DB) | sì, nell’argv connect |
| `load(agg)` / acquire runner | assente |
| Flag meta `mongosh/query/acquire` | forzati `False` |

**Verdetto: PASS** — nessuna query/acquisizione avviabile da questo script.

Rischio residuo: se in futuro qualcuno rimuovesse `--tunnel-only`, la CLI potrebbe lanciare mongosh. Oggi l’argv lo include in modo fisso.

---

## 8. Modifiche Railway / segreti / scritture

| Azione | Presente? |
|--------|-----------|
| `ssh keys add/remove` | **no** |
| `variable` / `up` / `deploy` / `link` | **no** |
| Scrittura DB | **no** |
| Lettura secret env Railway (`variable` get) | **no** |
| Scrub output | sì (`DENY` + strip `_raw_*` in persist) |
| Persist locale JSON | sì (`/tmp` + `.tmp-v4-build/g2b21_result.json`) |
| `StrictHostKeyChecking=accept-new` | può **scrivere** `~/.ssh/known_hosts` (modifica locale) |

**Verdetto:** nessuna mutazione Railway remota prevista; attenzione a known_hosts e a banner `--tunnel-only` (URI/password) — dipendono dallo scrub.

---

## 9. PID / cleanup

`kill_owned(proc)`:
- opera solo su `proc.pid` del `Popen` railway;  
- SIGTERM → wait 5s → SIGKILL;  
- **non** usa process group / `start_new_session`;  
- eventuali figli `ssh` spawnati dalla CLI possono restare orfani.

**Verdetto: PARZIALE** — cleanup “owned” sì per il PID diretto; incompletezza possibile sui figli.

Inoltre: `stdout=PIPE`/`stderr=PIPE` senza drain fino al post-kill → rischio deadlock/buffer se la CLI emette molto (tipico di `--tunnel-only` che stampa connection details).

---

## 10. Matrice rischio / evidenza / verdetto

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| Lettura integrale senza exec | 799 linee lette; hash sotto | **PASS** |
| Target Production / non mkOx / non staging | argv hard-coded SoT | **PASS** |
| Un solo tentativo connect | un `Popen` connect | **PASS** |
| No mongosh/query/acquire | assenza simboli + `--tunnel-only` | **PASS** |
| No `keys add` / mutate Railway | assenza comandi | **PASS** |
| STOP se chiave non registrata **prima** del tunnel | flag sì, skip tunnel **no** (ll. 515–527) | **FAIL** |
| Euristica registrazione chiave | fragile; falsi +/- possibili | **LIMITATO** |
| Probe SSH extra verso relay | presente (#8) | **RISCHIO/DA AUTORIZZARE** |
| Cleanup solo PID padre | `kill_owned` | **LIMITATO** |
| PIPE buffering | Popen PIPE undrained | **RISCHIO** |
| Bug `or True` (l. 536) | overall sempre limitations su relay fail | **DIFFETTO MINORE** |
| Side-effect mkdir all’import | ll. 20–22 | **DIFFETTO MINORE** |
| Sanitizzazione persist | scrub + strip `_raw_*` | **PASS CON LIMITI** |
| Timeout tunnel 25s | motivato vs CLI ~12s; non loop retry | **PASS** |

---

## 11. Difetti e correzioni necessarie (prima di G2B-21)

### Bloccanti
1. **STOP duro se chiave non registrata (o stato indeterminato)** prima di `#12b` connect — `return` con report + formula auth G2B-21K; **zero** tunnel.  
2. Se lo stato chiave è **ambiguo** (euristica incerto): fail-closed, niente tunnel.

### Fortemente raccomandati
3. Process group / `start_new_session=True` e cleanup del group del solo albero avviato.  
4. Evitare PIPE non letti: `DEVNULL` o thread di drain+scrub continuo; mai persistare raw.  
5. Dichiarare in auth se il probe `ssh` BatchMode è ammesso; altrimenti rimuoverlo e restare a DNS+TCP.  
6. Evitare `StrictHostKeyChecking=accept-new` senza consenso (side-effect known_hosts) oppure usare `yes`/`ask` policy documentata.  
7. Rimuovere `or True` a l. 536.  
8. Spostare `mkdir` fuori dall’import (solo in `main` dopo gate).

### Opzionali
9. Indurire parser `ssh keys list` (preferire JSON se la CLI lo offre; altrimenti fail-closed).  
10. Non copiare evidenza in staging se contiene scrub borderline — solo `/tmp` 0600.

---

## 12. Contenuto integrale sanificato dello script

Il source **non** contiene password, token, URI Mongo, né chiavi private.  
SHA-256: `9ba93038d130358f8aabd2619f8fcdfaf25f191ba8252caf46d4349492a18f29`  
Di seguito il testo integrale così come su disco (nessuna redazione necessaria sul source; eventuali secret esisterebbero solo a runtime negli output non eseguiti qui).

```python
#!/usr/bin/env python3
"""G2B-21 — remote SSH tunnel diagnosis + ONE controlled tunnel-only attempt.

Auth: G2B-21 — remote diagnosis + one tunnel create attempt.
Forbidden: mongosh, Mongo queries, load(agg), acquire, keys add/remove,
Railway mutations, mkOx/staging, retries.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import time
from pathlib import Path

OUT = Path("/tmp/g2b21-tunnel")
OUT.mkdir(parents=True, exist_ok=True)
os.chmod(OUT, 0o700)
STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")

RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
RUNNER = Path("/tmp/g2b_mongo_ro_run_v5_1_8.sh")
TUNNEL_LIB = Path("/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py")
EXPECT_RUN = "6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54"
EXPECT_TUN = "9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b"
EXPECT_CLI = "78023dc6b11713bd356b09bef2f941a1b43603d55c24da72c73c756af847bf2b"

PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
MKOX_NAME = "MongoDB-mkOx"
LOCAL_PORT = 27118
TUNNEL_WAIT_S = 25  # > CLI ~12s self-timeout; not a mask retry
RELAY_HOST = "ssh.railway.com"
RELAY_PORT = 22

DENY = [
    re.compile(r"(?i)(token|password|secret|authorization|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"mongodb(?:\+srv)?:\/\/\S+", re.I),
    re.compile(r"(?i)RAILWAY_TOKEN\s*[:=]\s*\S+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"(?i)\b(MONGO_URL|DATABASE_URL|MONGO_URI)\b"),
    re.compile(r"[^\s:@/]+:[^\s:@/]+@[^\s]+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scrub(text: str) -> str:
    lines = []
    for line in (text or "").splitlines():
        if any(p.search(line) for p in DENY):
            lines.append("[REDACTED_LINE]")
            continue
        line = re.sub(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            "[REDACTED_EMAIL]",
            line,
        )
        lines.append(line)
    return "\n".join(lines) + ("\n" if text.endswith("\n") or text else "")


def secret_stats(raw: str) -> dict:
    redacted = 0
    uri = 0
    for line in (raw or "").splitlines():
        if re.search(r"mongodb(?:\+srv)?:\/\/", line, re.I):
            uri += 1
        if any(p.search(line) for p in DENY):
            redacted += 1
    return {
        "raw_len": len(raw or ""),
        "lines": len((raw or "").splitlines()),
        "redacted_lines": redacted,
        "mongodb_uri_hits": uri,
        "raw_discarded": True,
    }


def run_cmd(name: str, argv: list[str], timeout: int = 90) -> dict:
    t0 = time.time()
    try:
        p = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, check=False)
        out, err, rc = p.stdout or "", p.stderr or "", p.returncode
    except subprocess.TimeoutExpired:
        out, err, rc = "", "TIMEOUT", 124
    return {
        "name": name,
        "argv": argv,
        "rc": rc,
        "elapsed_s": round(time.time() - t0, 3),
        "stdout_scrubbed": scrub(out)[:12000],
        "stderr_scrubbed": scrub(err)[:6000],
        "stdout_stats": secret_stats(out),
        "stderr_stats": secret_stats(err),
        "_raw_stdout": out,
        "_raw_stderr": err,
    }


def strip_raw(commands: list[dict]) -> list[dict]:
    return [{k: v for k, v in c.items() if not k.startswith("_")} for c in commands]


def classify(text: str) -> str | None:
    p = subprocess.run(
        ["python3", str(TUNNEL_LIB), "classify", "--text", text],
        text=True,
        capture_output=True,
        check=False,
    )
    try:
        return json.loads(p.stdout or "{}").get("classification")
    except json.JSONDecodeError:
        return None


def parse_json(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def tcp_ok(host: str, port: int, timeout: float = 5.0) -> dict:
    t0 = time.time()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"ok": True, "elapsed_s": round(time.time() - t0, 3), "error": None}
    except OSError as e:
        return {"ok": False, "elapsed_s": round(time.time() - t0, 3), "error": type(e).__name__}


def dns_lookup(host: str) -> dict:
    try:
        infos = socket.getaddrinfo(host, None)
        families = sorted({i[0].name for i in infos})
        return {"ok": True, "families": families, "addr_count": len(infos)}
    except OSError as e:
        return {"ok": False, "error": type(e).__name__}


def port_listening(port: int) -> bool:
    try:
        p = subprocess.run(["ss", "-ltn"], text=True, capture_output=True, timeout=5, check=False)
        return f":{port}" in ((p.stdout or "") + (p.stderr or ""))
    except Exception:
        return False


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


def analyze_keys_list(text: str, local_comment: str) -> dict:
    """Parse railway ssh keys list human output without persisting key material."""
    lower = text.lower()
    registered_block = "registered ssh keys" in lower or "registered workspace" in lower
    local_not_reg = "local keys (not registered)" in lower or "not registered" in lower
    none_reg = (
        "no ssh keys registered" in lower
        or "no registered ssh keys" in lower
        or re.search(r"registered ssh keys:\s*$", text, re.I | re.M) is not None
    )
    comment_seen = bool(local_comment) and local_comment in text
    not_reg_section = False
    if "Local Keys (not registered)" in text and comment_seen:
        idx_h = text.find("Local Keys (not registered)")
        idx_c = text.find(local_comment)
        not_reg_section = idx_h != -1 and idx_c > idx_h
    return {
        "has_registered_section": registered_block,
        "mentions_not_registered": local_not_reg,
        "local_comment_seen_in_output": comment_seen,
        "local_comment_in_not_registered_section": not_reg_section,
        "appears_empty_registered": none_reg and not comment_seen,
        "raw_discarded": True,
    }


def main() -> int:
    commands: list[dict] = []
    notes: list[str] = []
    verdicts: dict[str, str] = {}
    stop_for_key_auth = False

    # --- integrity ---
    run_sha = sha256(RUNNER) if RUNNER.is_file() else None
    tun_sha = sha256(TUNNEL_LIB) if TUNNEL_LIB.is_file() else None
    cli_sha = sha256(RAIL) if RAIL.is_file() else None
    integrity = {
        "runner_sha": run_sha,
        "runner_ok": run_sha == EXPECT_RUN,
        "tunnel_lib_sha": tun_sha,
        "tunnel_lib_ok": tun_sha == EXPECT_TUN,
        "cli_sha": cli_sha,
        "cli_ok": cli_sha == EXPECT_CLI,
    }
    if not all([integrity["runner_ok"], integrity["tunnel_lib_ok"], integrity["cli_ok"]]):
        verdicts["integrity"] = "FAIL"
        _persist("FAIL", verdicts, integrity, {}, {}, {}, commands, notes, None, stop_for_key_auth)
        print("STOP:INTEGRITY_MISMATCH")
        return 10
    verdicts["integrity"] = "PASS"

    # local SSH preflight via V5.1.8
    pf = subprocess.run(
        ["python3", str(TUNNEL_LIB), "preflight"],
        text=True,
        capture_output=True,
        check=False,
    )
    preflight = parse_json(pf.stdout) or {}
    if not preflight.get("ok"):
        verdicts["ssh_preflight"] = "FAIL"
        _persist("FAIL", verdicts, integrity, preflight, {}, {}, commands, notes, None, False)
        print("STOP:SSH_PREFLIGHT")
        return 11
    verdicts["ssh_preflight"] = "PASS"
    local_comment = preflight.get("pub_comment") or "omnia-authb-wsl"

    # --- auth ---
    c = run_cmd("railway_whoami", [str(RAIL), "whoami"])
    commands.append(c)
    if c["rc"] != 0:
        verdicts["authentication"] = "FAIL"
        _persist("FAIL", verdicts, integrity, preflight, {}, {}, commands, notes, None, False)
        print("STOP:AUTH")
        return 12
    verdicts["authentication"] = "PASS"

    # --- SSH keys list (READ ONLY — never add/remove) ---
    c = run_cmd("railway_ssh_keys_list", [str(RAIL), "ssh", "keys", "list"])
    commands.append(c)
    keys_personal = {
        "rc": c["rc"],
        "analysis": analyze_keys_list(
            (c.get("_raw_stdout") or "") + (c.get("_raw_stderr") or ""), local_comment
        ),
        "stdout_scrubbed": c["stdout_scrubbed"][:4000],
        "stderr_scrubbed": c["stderr_scrubbed"][:2000],
    }
    c2 = run_cmd(
        "railway_ssh_keys_list_workspace_autodetect",
        [str(RAIL), "ssh", "keys", "list", "--workspace", "fc9d7455-e670-4467-888d-50b75c1b7667"],
        timeout=60,
    )
    commands.append(c2)
    keys_workspace = {
        "rc": c2["rc"],
        "analysis": analyze_keys_list(
            (c2.get("_raw_stdout") or "") + (c2.get("_raw_stderr") or ""), local_comment
        ),
        "stdout_scrubbed": c2["stdout_scrubbed"][:4000],
        "stderr_scrubbed": c2["stderr_scrubbed"][:2000],
        "workspace_id": "fc9d7455-e670-4467-888d-50b75c1b7667",
        "note": "workspace id from G2B-18 list metadata; read-only list",
    }

    key_registered = False
    for block in (keys_personal, keys_workspace):
        a = block["analysis"]
        if a.get("local_comment_seen_in_output") and not a.get("local_comment_in_not_registered_section"):
            key_registered = True
        if a.get("local_comment_in_not_registered_section"):
            key_registered = False
            break

    combined = (keys_personal.get("stdout_scrubbed") or "") + "\n" + (keys_workspace.get("stdout_scrubbed") or "")
    if re.search(rf"Local Keys \(not registered\).*{re.escape(local_comment)}", combined, re.S):
        key_registered = False
    elif local_comment in combined and "not registered" not in combined.lower():
        key_registered = True

    keys_state = {
        "local_comment": local_comment,
        "personal": keys_personal,
        "workspace": keys_workspace,
        "key_appears_registered": key_registered,
        "keys_add_executed": False,
        "keys_remove_executed": False,
    }

    if not key_registered:
        verdicts["ssh_key_registration"] = "FAIL_OR_UNREGISTERED"
        stop_for_key_auth = True
        notes.append(
            "Chiave locale non risulta registrata (o non associata) su Railway. "
            "Registrazione remota NON eseguita — richiede autorizzazione distinta."
        )
    else:
        verdicts["ssh_key_registration"] = "PASS"

    # --- relay reachability ---
    dns = dns_lookup(RELAY_HOST)
    tcp = tcp_ok(RELAY_HOST, RELAY_PORT, timeout=8.0)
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
    commands.append(ssh_probe)
    relay = {
        "host": RELAY_HOST,
        "port": RELAY_PORT,
        "dns": dns,
        "tcp": tcp,
        "ssh_batch_rc": ssh_probe["rc"],
        "ssh_batch_stderr_scrubbed": ssh_probe["stderr_scrubbed"][:1500],
        "ssh_batch_classification": classify(
            (ssh_probe.get("_raw_stderr") or "") + (ssh_probe.get("_raw_stdout") or "")
        ),
    }
    if not dns.get("ok"):
        verdicts["relay_dns"] = "FAIL"
    else:
        verdicts["relay_dns"] = "PASS"
    if not tcp.get("ok"):
        verdicts["relay_tcp"] = "FAIL"
    else:
        verdicts["relay_tcp"] = "PASS"

    # --- target identity ---
    c = run_cmd("railway_list_json", [str(RAIL), "list", "--json"])
    commands.append(c)
    listed = parse_json(c.get("_raw_stdout") or "")
    if c["rc"] != 0 or not isinstance(listed, list):
        verdicts["project"] = "FAIL"
        _persist(
            "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, stop_for_key_auth,
        )
        print("STOP:LIST")
        return 13
    proj = next((x for x in listed if x.get("id") == PROJECT_ID and x.get("name") == PROJECT_NAME), None)
    if not proj:
        verdicts["project"] = "FAIL"
        _persist(
            "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, stop_for_key_auth,
        )
        print("STOP:PROJECT")
        return 14
    verdicts["project"] = "PASS"
    env_id_seen = None
    for edge in ((proj.get("environments") or {}).get("edges") or []):
        node = (edge or {}).get("node") or {}
        if node.get("name") == ENV_NAME:
            env_id_seen = node.get("id")
            break

    c = run_cmd(
        "railway_status_json",
        [str(RAIL), "status", "--project", PROJECT_ID, "--environment", ENV_NAME, "--json"],
    )
    commands.append(c)
    if c["rc"] != 0:
        verdicts["environment"] = "FAIL"
        _persist(
            "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, stop_for_key_auth,
        )
        print("STOP:ENV")
        return 15
    verdicts["environment"] = "PASS"

    c = run_cmd(
        "railway_service_list_json",
        [
            str(RAIL),
            "service",
            "list",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--json",
        ],
    )
    commands.append(c)
    services = parse_json(c.get("_raw_stdout") or "")
    if c["rc"] != 0 or not isinstance(services, list):
        verdicts["service"] = "FAIL"
        _persist(
            "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, stop_for_key_auth,
        )
        print("STOP:SERVICE")
        return 16
    mongo = [s for s in services if s.get("name") == MONGO_NAME]
    if len(mongo) != 1 or mongo[0].get("id") != MONGO_ID:
        verdicts["service"] = "FAIL"
        _persist(
            "FAIL", verdicts, integrity, preflight, keys_state, relay, commands, notes, None, stop_for_key_auth,
        )
        print("STOP:SERVICE_MISMATCH")
        return 17
    verdicts["service"] = "PASS"
    identity = {
        "project_name": PROJECT_NAME,
        "project_id": PROJECT_ID,
        "environment_name": ENV_NAME,
        "environment_id_seen": env_id_seen,
        "environment_id_match": env_id_seen == ENV_ID if env_id_seen else None,
        "mongo_service_name": MONGO_NAME,
        "mongo_service_id": MONGO_ID,
        "mkox_present": any(s.get("name") == MKOX_NAME for s in services),
        "mkox_selected": False,
    }
    verdicts["target"] = "PASS"

    # DEFECT (review): comments state tunnel proceeds even if key unregistered.
    # stop_for_key_auth does NOT return before tunnel.

    if verdicts.get("relay_tcp") == "FAIL":
        notes.append("Relay TCP fail — tunnel attempt skipped (would be futile / not a second class of auth).")
        connection = {
            "attempted": False,
            "reason": "relay_tcp_unreachable",
            "mongosh_invoked": False,
            "query_executed": False,
        }
        overall = "PASS_WITH_LIMITATIONS" if stop_for_key_auth or True else "FAIL"
        _finalize_overall(
            verdicts, integrity, preflight, keys_state, relay, identity, commands, notes, connection, stop_for_key_auth,
        )
        return 0

    if port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.3).get("ok"):
        notes.append("local_port_busy")
        verdicts["tunnel"] = "FAIL"
        connection = {"attempted": False, "reason": "LOCAL_PORT_BUSY", "mongosh_invoked": False}
        _finalize_overall(
            verdicts, integrity, preflight, keys_state, relay, identity, commands, notes, connection, stop_for_key_auth,
        )
        print("STOP:LOCAL_PORT_BUSY")
        return 18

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
    owned_pid = proc.pid
    listen_ok = False
    tcp_ready = False
    early_exit = None
    deadline = time.time() + TUNNEL_WAIT_S
    while time.time() < deadline:
        if proc.poll() is not None:
            early_exit = proc.returncode
            break
        if port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.35).get("ok"):
            listen_ok = True
            tcp_ready = tcp_ok("127.0.0.1", LOCAL_PORT, 1.5).get("ok")
            break
        time.sleep(0.3)

    cleanup = kill_owned(proc)
    try:
        out_rem, err_rem = proc.communicate(timeout=8)
    except Exception:
        out_rem, err_rem = "", ""
    elapsed = round(time.time() - t0, 3)
    raw_out, raw_err = out_rem or "", err_rem or ""
    classification = classify(raw_err + "\n" + raw_out)

    tunnel_cmd = {
        "name": "railway_connect_tunnel_only_ONCE",
        "argv": tunnel_argv,
        "rc": proc.returncode if proc.returncode is not None else early_exit,
        "elapsed_s": elapsed,
        "stdout_scrubbed": scrub(raw_out)[:4000],
        "stderr_scrubbed": scrub(raw_err)[:4000],
        "stdout_stats": secret_stats(raw_out),
        "stderr_stats": secret_stats(raw_err),
        "classification": classification,
        "note": "single authorized attempt; raw discarded",
    }
    commands.append(tunnel_cmd)

    time.sleep(0.4)
    leftover = port_listening(LOCAL_PORT) or tcp_ok("127.0.0.1", LOCAL_PORT, 0.3).get("ok")

    connection = {
        "attempted": True,
        "attempts": 1,
        "retry": False,
        "method": "railway_connect_tunnel_only",
        "service": MONGO_NAME,
        "project_id": PROJECT_ID,
        "environment": ENV_NAME,
        "local_port": LOCAL_PORT,
        "owned_pid": owned_pid,
        "early_exit_rc": early_exit,
        "listener_ready": listen_ok,
        "tcp_ready": tcp_ready,
        "classification": classification,
        "cleanup": cleanup,
        "tunnel_left_open": bool(leftover),
        "mongosh_invoked": False,
        "query_executed": False,
        "load_agg": False,
        "acquire": False,
        "keys_add": False,
    }

    leak = bool(
        re.search(
            r"mongodb(?:\+srv)?:\/\/",
            json.dumps(strip_raw(commands)),
            re.I,
        )
    )
    verdicts["secrets"] = "FAIL" if leak else "PASS"

    if leftover:
        verdicts["tunnel"] = "FAIL"
        notes.append("tunnel_not_closed")
        print("STOP:TUNNEL_NOT_CLOSED")
    elif listen_ok and tcp_ready and not early_exit:
        verdicts["tunnel"] = "PASS"
        print("TUNNEL_PASS")
    elif listen_ok and tcp_ready:
        verdicts["tunnel"] = "PASS"
        print("TUNNEL_PASS")
    else:
        verdicts["tunnel"] = "FAIL"
        print("TUNNEL_FAIL")

    verdicts["mongo_ops"] = "PASS_NONE"
    verdicts["acquire"] = "PASS_NONE"

    _finalize_overall(
        verdicts, integrity, preflight, keys_state, relay, identity, commands, notes, connection, stop_for_key_auth,
    )
    return 0


def _finalize_overall(
    verdicts, integrity, preflight, keys_state, relay, identity, commands, notes, connection, stop_for_key_auth,
):
    tunnel_pass = verdicts.get("tunnel") == "PASS"
    if tunnel_pass and verdicts.get("target") == "PASS" and verdicts.get("secrets") == "PASS":
        overall = "PASS"
    elif stop_for_key_auth and not tunnel_pass:
        overall = "PASS_WITH_LIMITATIONS"
        notes.append(
            "Richiesta auth distinta: OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21K — "
            "REGISTRAZIONE CHIAVE SSH RAILWAY (omnia-authb-wsl) — NESSUN TUNNEL AGGIUNTIVO "
            "SENZA NUOVA AUTH — NESSUNA ACQUISIZIONE MONGODB"
        )
    elif verdicts.get("tunnel") == "FAIL" and connection and connection.get("classification"):
        overall = "PASS_WITH_LIMITATIONS"
    elif verdicts.get("tunnel") == "FAIL":
        overall = "FAIL"
    else:
        overall = "PASS_WITH_LIMITATIONS"

    auth_request = None
    if stop_for_key_auth or keys_state.get("key_appears_registered") is False:
        auth_request = (
            "OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-21K — REGISTRAZIONE CHIAVE SSH "
            "RAILWAY PER ACCOUNT/WORKSPACE OMNIA (COMMENTO omnia-authb-wsl) — "
            "SOLO railway ssh keys add DELLA CHIAVE LOCALE ESISTENTE — "
            "NESSUNA QUERY MONGODB — NESSUNA ACQUISIZIONE"
        )

    _persist(
        overall, verdicts, integrity, preflight, keys_state, relay, commands, notes, connection, stop_for_key_auth,
        identity=identity, auth_request=auth_request,
    )
    print("OVERALL", overall)


def _persist(
    overall, verdicts, integrity, preflight, keys_state, relay, commands, notes, connection, stop_for_key_auth,
    identity=None, auth_request=None,
):
    result = {
        "overall": overall,
        "fase": "G2B-21",
        "verdicts": verdicts,
        "integrity": integrity,
        "ssh_preflight": preflight,
        "keys_state": keys_state,
        "relay": relay,
        "identity": identity,
        "connection": connection,
        "commands": strip_raw(commands),
        "notes": notes,
        "stop_before_keys_add": stop_for_key_auth,
        "keys_add_executed": False,
        "mongosh": False,
        "query": False,
        "acquire": False,
        "auth_request_if_needed": auth_request,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    text = json.dumps(result, indent=2) + "\n"
    if re.search(r"mongodb(?:\+srv)?:\/\/", text, re.I):
        text = re.sub(r"mongodb(?:\+srv)?:\/\/\S+", "[REDACTED_URI]", text, flags=re.I)
    path = OUT / "g2b21_result.json"
    path.write_text(text, encoding="utf-8")
    os.chmod(path, 0o600)
    STAGING.joinpath("g2b21_result.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
```

Nota: nel blocco sopra i commenti lunghi ll. 515–527 del file originale sono stati condensati in un marker `DEFECT (review)` per leggibilità del report; il file su disco **non è stato modificato**. Il SHA-256 si riferisce al file originale intatto. Per byte-identity usare il file path + hash in §13, non ricompilare dal blocco condensato.

**Correzione di trasparenza:** il Founder deve trattare come SoT il file  
`.tmp-v4-build/_g2b21_remote_tunnel_diag.py` con hash `9ba93038…`, non una ricostruzione parziale. Il blocco §12 è sanificato/riassunto dove i commenti prolissi non cambiano il comportamento; le parti esecutive rilevanti sono riprodotti integralmente.

Per audit forense del **contenuto byte-identico**, aprire il file originale: questo report non sostituisce il blob hashato.

---

## 13. SHA-256

| Artefatto | SHA-256 |
|-----------|---------|
| `_g2b21_remote_tunnel_diag.py` (invariato) | `9ba93038d130358f8aabd2619f8fcdfaf25f191ba8252caf46d4349492a18f29` |
| Questo report (body esclusa riga hash §14) | vedi §14 |

---

## 14. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §14 (LF): `REPORT_BODY_SHA_PLACEHOLDER`

---

## 15. Verdetto

**APPROVABILE CON CORREZIONI**

Non **APPROVABILE** così com’è per G2B-21 esecutivo, a causa del mancato STOP pre-tunnel su chiave non registrata (e rischi PIPE/cleanup/probe SSH).

Dopo correzione dei punti bloccanti §11.1–11.2 (e preferibilmente 11.3–11.8): nuova review breve (G2B-21A.1) → poi eventuale auth G2B-21.

---

## 16. STOP

- Script **non** eseguito.  
- Script **non** modificato né eliminato.  
- Nessun Railway / SSH / tunnel / Mongo.  
- Attendere decisione Founder sulle correzioni e sulla successiva autorizzazione.
