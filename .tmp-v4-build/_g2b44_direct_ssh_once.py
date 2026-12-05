#!/usr/bin/env python3
"""G2B-44/44C prepared ONE-SHOT direct OpenSSH tunnel — bypass railway connect.

DO NOT RUN without distinct Founder auth (G2B-44R).
Arming: G2B44_DIRECT_SSH=1 AND G2B44_SSH_USER=<Service Instance ID>

G2B-44C: SSH username MUST be Railway Service Instance ID — NEVER Service ID,
deployment ID, or runtime instance ID. Local evidence does NOT contain the SI ID;
Founder must supply it (dashboard Ctrl+K → Copy Service Instance ID).

Perimeter:
- one OpenSSH process (no railway connect)
- hold ~12s with continuous listener/owner monitoring
- at most one mongosh --norc --quiet --eval quit(0)
- no AGG / queries / document reads / acquire
- cleanup + port-free check on every path
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote

STAGING = Path("/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build")
ACQ_PATH = STAGING / "_g2b22_acquire_once.py"
SELF_PATH = Path(__file__).resolve()
EXPECTED_SELF_SHA = os.environ.get("G2B44_EXPECTED_SHA", "").strip()

RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
# G2B-45A: passphrase-less key dedicated to Railway native SSH (not the old locked id_ed25519).
SSH_KEY = Path("/home/omnia/.ssh/omnia_railway_ed25519")
SSH_PUB = Path("/home/omnia/.ssh/omnia_railway_ed25519.pub")
# Public fingerprint of omnia-railway-wsl. No private material.
EXPECTED_PUBKEY_FINGERPRINT = "SHA256:MoJoO2GD4wni7mg7fGUAxDPHpYpzX4Ya2pxjmwZqjq4"
EXPECTED_PUB_BLOB = (
    "AAAAC3NzaC1lZDI1NTE5AAAAILdr4mTNSfGB9s96WqLrNjIzFIIWgd+tBaENzLZQEasb"
)
RELAY_HOST = "ssh.railway.com"

PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_SERVICE_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
# Known local IDs that are NOT valid SSH usernames (Service Instance ID).
MONGO_DEPLOYMENT_ID = "40e01363-b61f-4c7e-8bec-c6e666b42250"
MONGO_RUNTIME_INSTANCE_ID = "1b4222d3-4d06-4a2f-a96a-a8b0c5a78288"
# G2B-44C: Service Instance ID NOT present in local evidence → no default pin.
LOCAL_SERVICE_INSTANCE_ID = None
SSH_USER_REQUIRED_ENV = "G2B44_SSH_USER"
FORBIDDEN_SSH_USERNAMES = {
    MONGO_SERVICE_ID,
    MONGO_DEPLOYMENT_ID,
    MONGO_RUNTIME_INSTANCE_ID,
}

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 27118
REMOTE_HOST = "127.0.0.1"
REMOTE_PORT = 27017
HOLD_S_DEFAULT = 12.0

OUT = Path("/tmp/g2b44-direct-ssh")
RESULT = OUT / "g2b44_result.json"

DASHBOARD_SI_HOWTO = (
    "Railway Dashboard → project omnia-api → environment production → "
    "service MongoDB → Ctrl+K (command palette) → Copy Service Instance ID "
    "(NOT Service ID, NOT deployment ID, NOT runtime instance ID)"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_acq():
    spec = importlib.util.spec_from_file_location("g2b22_acq_lib", ACQ_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def resolve_ssh_user() -> dict:
    """G2B-44C: require Founder-supplied Service Instance ID; reject Service ID etc."""
    raw = (os.environ.get(SSH_USER_REQUIRED_ENV) or "").strip()
    out = {
        "ok": False,
        "ssh_user": None,
        "ssh_user_source": None,
        "local_service_instance_id": LOCAL_SERVICE_INSTANCE_ID,
        "reason": None,
        "dashboard_howto": DASHBOARD_SI_HOWTO,
        "rejected_if_equal_to": sorted(FORBIDDEN_SSH_USERNAMES),
    }
    if LOCAL_SERVICE_INSTANCE_ID:
        # Reserved if future local evidence recovers SI id
        out["ssh_user"] = LOCAL_SERVICE_INSTANCE_ID
        out["ssh_user_source"] = "local_evidence"
    if not raw:
        if out["ssh_user"]:
            out["ok"] = True
            out["reason"] = "LOCAL_SERVICE_INSTANCE_ID"
            return out
        out["reason"] = "SSH_SERVICE_INSTANCE_ID_REQUIRED"
        return out
    if raw in FORBIDDEN_SSH_USERNAMES:
        out["reason"] = "SSH_USER_IS_NOT_SERVICE_INSTANCE_ID"
        out["provided"] = raw
        if raw == MONGO_SERVICE_ID:
            out["detail"] = "provided_value_is_service_id"
        elif raw == MONGO_DEPLOYMENT_ID:
            out["detail"] = "provided_value_is_deployment_id"
        elif raw == MONGO_RUNTIME_INSTANCE_ID:
            out["detail"] = "provided_value_is_runtime_instance_id"
        return out
    if not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        raw,
        flags=re.I,
    ):
        out["reason"] = "SSH_USER_NOT_UUID"
        return out
    out["ok"] = True
    out["ssh_user"] = raw
    out["ssh_user_source"] = f"env:{SSH_USER_REQUIRED_ENV}"
    out["reason"] = "FOUNDER_SUPPLIED_SERVICE_INSTANCE_ID"
    return out


def _ssh_keygen_fingerprint(path: Path) -> str | None:
    p = subprocess.run(
        ["ssh-keygen", "-lf", str(path), "-E", "sha256"],
        text=True,
        capture_output=True,
        check=False,
    )
    if p.returncode != 0:
        return None
    # Format: "256 SHA256:xxxx comment (ED25519)"
    parts = (p.stdout or "").strip().split()
    for part in parts:
        if part.startswith("SHA256:"):
            return part
    return None


def _private_key_unlockable_without_passphrase() -> bool:
    """True if ssh-keygen can read private key with empty passphrase."""
    p = subprocess.run(
        ["ssh-keygen", "-y", "-f", str(SSH_KEY), "-P", ""],
        text=True,
        capture_output=True,
        check=False,
    )
    return p.returncode == 0 and bool((p.stdout or "").strip())


def _agent_has_expected_fingerprint() -> dict:
    out = {
        "agent_reachable": False,
        "has_expected_fingerprint": False,
        "ssh_add_rc": None,
        "auth_sock_set": bool(os.environ.get("SSH_AUTH_SOCK")),
    }
    p = subprocess.run(
        ["ssh-add", "-l", "-E", "sha256"],
        text=True,
        capture_output=True,
        check=False,
    )
    out["ssh_add_rc"] = p.returncode
    blob = (p.stdout or "") + (p.stderr or "")
    # rc 0 = has keys; 1 = no identities; 2 = cannot connect to agent
    if p.returncode == 2 or "Could not open a connection" in blob:
        return out
    out["agent_reachable"] = True
    out["has_expected_fingerprint"] = EXPECTED_PUBKEY_FINGERPRINT in blob
    return out


def verify_ssh_key_material() -> dict:
    """G2B-45: prove local key material matches registered pub and is presentable.

    Presentable means: either private key has no passphrase, or ssh-agent holds
    the expected fingerprint. BatchMode cannot prompt for a passphrase.
    """
    out: dict = {
        "ok": False,
        "reason": None,
        "ssh_key_path": str(SSH_KEY),
        "ssh_pub_path": str(SSH_PUB),
        "expected_fingerprint": EXPECTED_PUBKEY_FINGERPRINT,
        "priv_exists": SSH_KEY.is_file(),
        "pub_exists": SSH_PUB.is_file(),
        "pub_fingerprint": None,
        "priv_fingerprint": None,
        "pub_blob_matches_registered": False,
        "fingerprints_match": False,
        "private_unlockable_empty_pass": False,
        "agent": None,
        "will_use_explicit_identity": True,
        "identities_only": True,
    }
    if not out["priv_exists"] or not out["pub_exists"]:
        out["reason"] = "SSH_KEY_PAIR_MISSING"
        return out
    try:
        pub_parts = SSH_PUB.read_text(encoding="utf-8").strip().split()
    except OSError:
        out["reason"] = "SSH_PUB_UNREADABLE"
        return out
    if len(pub_parts) < 2 or pub_parts[1] != EXPECTED_PUB_BLOB:
        out["reason"] = "SSH_PUB_BLOB_MISMATCH_REGISTERED"
        return out
    out["pub_blob_matches_registered"] = True
    out["pub_fingerprint"] = _ssh_keygen_fingerprint(SSH_PUB)
    out["priv_fingerprint"] = _ssh_keygen_fingerprint(SSH_KEY)
    if out["pub_fingerprint"] != EXPECTED_PUBKEY_FINGERPRINT:
        out["reason"] = "SSH_PUB_FINGERPRINT_MISMATCH"
        return out
    if out["priv_fingerprint"] != out["pub_fingerprint"]:
        out["reason"] = "SSH_PRIV_PUB_FINGERPRINT_MISMATCH"
        return out
    out["fingerprints_match"] = True
    out["private_unlockable_empty_pass"] = _private_key_unlockable_without_passphrase()
    agent = _agent_has_expected_fingerprint()
    out["agent"] = agent
    if out["private_unlockable_empty_pass"]:
        out["ok"] = True
        out["reason"] = "SSH_KEY_PRESENTABLE_FILE"
        out["presentation"] = "identity_file_no_passphrase"
        return out
    if agent.get("has_expected_fingerprint"):
        out["ok"] = True
        out["reason"] = "SSH_KEY_PRESENTABLE_VIA_AGENT"
        out["presentation"] = "ssh_agent_has_fingerprint"
        return out
    out["reason"] = "SSH_PRIVATE_KEY_LOCKED_NO_AGENT"
    out["howto"] = (
        "In WSL, unlock once: ssh-add /home/omnia/.ssh/id_ed25519 "
        "(enter passphrase). Then: ssh-add -l -E sha256 | grep "
        f"{EXPECTED_PUBKEY_FINGERPRINT}"
    )
    return out


def build_ssh_argv(ssh_user: str) -> list[str]:
    """Exact OpenSSH argv — no railway connect wrapper.

    ssh_user MUST be Service Instance ID (never Service ID).
    G2B-45: always pass explicit -i identity + IdentitiesOnly=yes so only
    the registered omnia-authb-wsl key is eligible (not other default keys).
    """
    if not ssh_user or ssh_user in FORBIDDEN_SSH_USERNAMES:
        raise ValueError("ssh_user_must_be_service_instance_id")
    # Absolute path required so OpenSSH cannot silently skip identity.
    key_path = str(SSH_KEY.resolve())
    return [
        "ssh",
        "-N",
        "-o",
        "BatchMode=yes",
        "-o",
        "ExitOnForwardFailure=yes",
        "-o",
        "StrictHostKeyChecking=accept-new",
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "ConnectTimeout=15",
        "-i",
        key_path,
        "-L",
        f"{LOCAL_HOST}:{LOCAL_PORT}:{REMOTE_HOST}:{REMOTE_PORT}",
        f"{ssh_user}@{RELAY_HOST}",
    ]


def kill_tree(proc: subprocess.Popen | None) -> dict:
    if proc is None:
        return {"cleaned": False, "reason": "no_proc"}
    if proc.poll() is not None:
        return {
            "cleaned": True,
            "reason": "already_exited",
            "pid": proc.pid,
            "rc": proc.returncode,
        }
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except Exception as e:
        try:
            proc.terminate()
        except Exception:
            return {"cleaned": False, "reason": f"term_err:{type(e).__name__}", "pid": proc.pid}
    deadline = time.time() + 5
    while time.time() < deadline:
        if proc.poll() is not None:
            return {
                "cleaned": True,
                "reason": "terminated",
                "pid": proc.pid,
                "pgid": proc.pid,
                "rc": proc.returncode,
            }
        time.sleep(0.1)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.wait(timeout=3)
    except Exception:
        pass
    return {
        "cleaned": True,
        "reason": "killed",
        "pid": proc.pid,
        "pgid": proc.pid,
        "rc": proc.returncode,
    }


def port_listening(acq) -> bool:
    return bool(acq.port_listening(LOCAL_PORT))


def write_result(result: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    text = json.dumps(result, indent=2) + "\n"
    RESULT.write_text(text, encoding="utf-8")
    try:
        STAGING.joinpath("g2b44_result.json").write_text(text, encoding="utf-8")
        os.chmod(STAGING / "g2b44_result.json", 0o600)
    except OSError:
        pass


def verify_port_free_independent() -> dict:
    p = subprocess.run(["ss", "-ltn"], text=True, capture_output=True, check=False)
    blob = (p.stdout or "") + (p.stderr or "")
    busy = bool(re.search(rf":{LOCAL_PORT}([^0-9]|$)", blob))
    return {"port": LOCAL_PORT, "free": not busy, "ss_rc": p.returncode}


def build_uri_from_vars() -> tuple[str | None, str]:
    """Fetch creds via railway variables (NOT railway connect)."""
    p = subprocess.run(
        [
            str(RAIL),
            "variables",
            "--project",
            PROJECT_ID,
            "--environment",
            ENV_NAME,
            "--service",
            MONGO_NAME,
            "--json",
        ],
        text=True,
        capture_output=True,
        timeout=90,
        check=False,
    )
    if p.returncode != 0:
        return None, "VARIABLES_RC"
    try:
        data = json.loads(p.stdout or "")
    except Exception:
        return None, "VARIABLES_PARSE"
    vars_map = data.get("variables") if isinstance(data.get("variables"), dict) else data
    if not isinstance(vars_map, dict):
        return None, "VARIABLES_SHAPE"
    user = vars_map.get("MONGOUSER") or vars_map.get("MONGO_USER")
    password = vars_map.get("MONGOPASSWORD") or vars_map.get("MONGO_PASSWORD")
    auth_db = vars_map.get("MONGO_AUTH_SOURCE") or "admin"
    if user and password:
        u = quote(str(user), safe="")
        pw = quote(str(password), safe="")
        return (
            f"mongodb://{u}:{pw}@{LOCAL_HOST}:{LOCAL_PORT}/?authSource={auth_db}",
            "from_user_pass",
        )
    return None, "NO_CREDS"


def main() -> int:
    if os.environ.get("G2B44_DIRECT_SSH") != "1":
        print("STOP:G2B44_DIRECT_SSH_NOT_ARMED")
        return 90

    self_bytes = SELF_PATH.read_bytes()
    self_sha = sha256_bytes(self_bytes)
    if EXPECTED_SELF_SHA and self_sha != EXPECTED_SELF_SHA:
        print("STOP:SHA_MISMATCH")
        print("expected", EXPECTED_SELF_SHA)
        print("actual", self_sha)
        return 91

    acq = load_acq()
    hold_s = float(os.environ.get("G2B44_HOLD_S", str(HOLD_S_DEFAULT)))
    ssh_res = resolve_ssh_user()
    result: dict = {
        "fase": "G2B-44C-DIRECT-SSH",
        "auth": "REQUIRES_DISTINCT_FOUNDER_AUTH_G2B44R",
        "script_sha256": self_sha,
        "acquire_invoked": False,
        "agg_invoked": False,
        "query_documents": False,
        "railway_connect_invoked": False,
        "retry": False,
        "attempts_tunnel": 1,
        "attempts_mongosh": 1,
        "hold_without_mongosh_s": hold_s,
        "ssh_identity": ssh_res,
        "ssh_user": ssh_res.get("ssh_user"),
        "ssh_user_source": ssh_res.get("ssh_user_source"),
        "mongo_service_id_not_for_ssh": MONGO_SERVICE_ID,
        "relay_host": RELAY_HOST,
        "forward": f"{LOCAL_HOST}:{LOCAL_PORT}:{REMOTE_HOST}:{REMOTE_PORT}",
        "remote_disarmed_until_si_id": not bool(ssh_res.get("ok")),
    }

    if not ssh_res.get("ok"):
        result.update(
            {
                "overall": "FAIL",
                "reason": str(ssh_res.get("reason") or "SSH_SERVICE_INSTANCE_ID_REQUIRED"),
                "dashboard_howto": DASHBOARD_SI_HOWTO,
            }
        )
        write_result(result)
        print("STOP:" + str(ssh_res.get("reason")))
        print("HOWTO:", DASHBOARD_SI_HOWTO)
        return 13

    ssh_user = str(ssh_res["ssh_user"])

    key_mat = verify_ssh_key_material()
    result["ssh_key_material"] = key_mat
    if not key_mat.get("ok"):
        result.update(
            {
                "overall": "FAIL",
                "reason": str(key_mat.get("reason") or "SSH_KEY_NOT_PRESENTABLE"),
                "howto": key_mat.get("howto"),
            }
        )
        write_result(result)
        print("STOP:" + str(key_mat.get("reason")))
        if key_mat.get("howto"):
            print("HOWTO:", key_mat.get("howto"))
        return 12

    # Identity via service list (not connect)
    sl = subprocess.run(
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
        text=True,
        capture_output=True,
        timeout=90,
        check=False,
    )
    services = json.loads(sl.stdout or "[]") if sl.returncode == 0 else []
    mongo = [s for s in services if s.get("name") == MONGO_NAME]
    mkox = [s for s in services if s.get("name") == "MongoDB-mkOx"]
    identity = {
        "project_name": PROJECT_NAME,
        "project_id": PROJECT_ID,
        "environment_name": ENV_NAME,
        "environment_id": ENV_ID,
        "mongo_service_name": MONGO_NAME,
        "mongo_service_id": (mongo[0].get("id") if mongo else None),
        "mongo_id_match": bool(mongo and mongo[0].get("id") == MONGO_SERVICE_ID),
        "mkox_present": bool(mkox),
        "mkox_selected": False,
    }
    result["identity"] = identity
    if not identity["mongo_id_match"]:
        result.update({"overall": "FAIL", "reason": "IDENTITY_MONGO_MISMATCH"})
        write_result(result)
        return 14

    if port_listening(acq):
        result.update({"overall": "FAIL", "reason": "LOCAL_PORT_BUSY"})
        result["port_check"] = verify_port_free_independent()
        write_result(result)
        return 18

    uri, uri_src = build_uri_from_vars()
    result["creds_source"] = uri_src
    result["creds_ok"] = bool(uri)
    if not uri:
        result.update({"overall": "FAIL", "reason": f"CREDS_{uri_src}"})
        write_result(result)
        return 20

    ssh_argv = build_ssh_argv(ssh_user)
    result["ssh_argv_shape"] = [
        a if a != str(SSH_KEY) else "[SSH_KEY]" for a in ssh_argv
    ]
    # Ensure no railway CLI connect wrapper slipped into argv[0]/argv command
    if ssh_argv[0] != "ssh" or any(a == "connect" for a in ssh_argv):
        result.update({"overall": "FAIL", "reason": "ARGV_NOT_PURE_OPENSSH"})
        write_result(result)
        return 21

    buckets_out: list[str] = []
    buckets_err: list[str] = []
    proc = None
    pin = None
    t_start = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    result["timestamp_start_utc"] = t_start

    try:
        proc = subprocess.Popen(
            ssh_argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )

        def drain(pipe, bucket):
            try:
                for line in iter(pipe.readline, ""):
                    bucket.append(line)
            except Exception:
                pass

        threading.Thread(target=drain, args=(proc.stdout, buckets_out), daemon=True).start()
        threading.Thread(target=drain, args=(proc.stderr, buckets_err), daemon=True).start()

        listen_ok = False
        t0 = time.time()
        while time.time() - t0 < 25:
            if proc.poll() is not None:
                break
            if port_listening(acq):
                listen_ok = True
                break
            time.sleep(0.2)

        tunnel_meta: dict = {
            "owned_pid": proc.pid,
            "listen_ready": listen_ok,
            "elapsed_s_to_ready": round(time.time() - t0, 3),
            "early_exit_rc": proc.poll(),
            "stdin_mode": "DEVNULL",
            "wrapper": "openssh_direct",
            "stdout_scrubbed": acq.scrub_text("".join(buckets_out))[:2000],
            "stderr_scrubbed": acq.scrub_text("".join(buckets_err))[:2000],
        }
        result["tunnel"] = tunnel_meta

        if not listen_ok:
            tunnel_meta["cleanup"] = kill_tree(proc)
            time.sleep(0.2)
            result["port_27118_free_after"] = verify_port_free_independent()["free"]
            result["port_check"] = verify_port_free_independent()
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = "TUNNEL_NOT_READY"
            result["discriminator"] = "SSH_NEVER_LISTENED_OR_EXITED_EARLY"
            write_result(result)
            print("G2B44 FAIL", result["discriminator"])
            return 1

        gate = acq.pre_mongosh_tunnel_gate(proc, LOCAL_PORT)
        tunnel_meta["pre_mongosh"] = {
            k: gate.get(k)
            for k in (
                "ok",
                "reason",
                "listener_owner_pid",
                "owner_relation",
                "local_address",
                "address_family",
                "ipv4_loopback_compatible",
                "ss_line",
                "monotonic_ms",
            )
        }
        if not gate.get("ok"):
            tunnel_meta["cleanup"] = kill_tree(proc)
            time.sleep(0.2)
            result["port_27118_free_after"] = verify_port_free_independent()["free"]
            result["port_check"] = verify_port_free_independent()
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = str(gate.get("reason"))
            result["discriminator"] = "GATE_FAIL"
            write_result(result)
            print("G2B44 FAIL GATE")
            return 1

        pin = acq.pin_listener_from_gate(gate)
        tunnel_meta["listener_pin"] = pin
        stable = acq.wait_stable_listener(LOCAL_PORT, pin, stable_ms=400, proc=proc)
        tunnel_meta["listener_stability"] = {
            k: stable.get(k)
            for k in (
                "ok",
                "reason",
                "stable_ms_required",
                "stable_ms_observed",
                "samples",
                "tcp_probe_used",
            )
        }
        if not stable.get("ok"):
            tunnel_meta["cleanup"] = kill_tree(proc)
            time.sleep(0.2)
            result["port_27118_free_after"] = verify_port_free_independent()["free"]
            result["port_check"] = verify_port_free_independent()
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = str(stable.get("reason"))
            result["discriminator"] = "STABILITY_FAIL"
            write_result(result)
            print("G2B44 FAIL STABILITY")
            return 1

        # Hold without mongosh
        hold_samples = []
        hold_t0 = time.time()
        child_died_during_hold = False
        while time.time() - hold_t0 < hold_s:
            if proc.poll() is not None:
                child_died_during_hold = True
                hold_samples.append(
                    {
                        "t": round(time.time() - hold_t0, 3),
                        "ok": False,
                        "reason": "SSH_PROC_EXITED",
                        "listening": False,
                        "ssh_rc": proc.returncode,
                    }
                )
                break
            sample = acq.assert_pinned_listener(LOCAL_PORT, pin, proc)
            hold_samples.append(
                {
                    "t": round(time.time() - hold_t0, 3),
                    "ok": sample.get("ok"),
                    "reason": sample.get("reason"),
                    "listening": sample.get("listening"),
                }
            )
            if not sample.get("ok"):
                child_died_during_hold = True
                break
            time.sleep(0.1)

        tunnel_meta["hold_without_mongosh"] = {
            "seconds_requested": hold_s,
            "seconds_elapsed": round(time.time() - hold_t0, 3),
            "child_died_during_hold": child_died_during_hold,
            "samples": len(hold_samples),
            "tail": hold_samples[-8:],
        }

        if child_died_during_hold:
            tunnel_meta["post_attempt_snapshot"] = acq.listener_snapshot(LOCAL_PORT, proc)
            tunnel_meta["cleanup"] = kill_tree(proc)
            time.sleep(0.2)
            pc = verify_port_free_independent()
            result["port_27118_free_after"] = pc["free"]
            result["port_check"] = pc
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = "SSH_CHILD_OR_LISTENER_LOST_DURING_HOLD"
            result["discriminator"] = "SPONTANEOUS_CHILD_DEATH"
            result["timestamp_end_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            write_result(result)
            print("G2B44 FAIL SPONTANEOUS_CHILD_DEATH")
            return 1

        pin_assert = acq.assert_pinned_listener(LOCAL_PORT, pin, proc)
        recheck = acq.pre_mongosh_tunnel_gate(proc, LOCAL_PORT)
        tunnel_meta["pre_mongosh_pin_assert"] = {
            "ok": pin_assert.get("ok"),
            "reason": pin_assert.get("reason"),
        }
        tunnel_meta["pre_mongosh_recheck"] = {
            "ok": recheck.get("ok"),
            "reason": recheck.get("reason"),
        }
        if not pin_assert.get("ok") or not recheck.get("ok"):
            tunnel_meta["cleanup"] = kill_tree(proc)
            time.sleep(0.2)
            pc = verify_port_free_independent()
            result["port_27118_free_after"] = pc["free"]
            result["port_check"] = pc
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = str(
                pin_assert.get("reason") if not pin_assert.get("ok") else recheck.get("reason")
            )
            result["discriminator"] = "PRE_MONGOSH_GATE_FAIL"
            write_result(result)
            print("G2B44 FAIL PRE_MONGOSH")
            return 1

        timed_out = False
        try:
            ms = subprocess.run(
                ["mongosh", uri, "--norc", "--quiet", "--eval", "quit(0)"],
                text=True,
                capture_output=True,
                timeout=60,
                check=False,
            )
            rc, out, err = ms.returncode, ms.stdout or "", ms.stderr or ""
        except subprocess.TimeoutExpired as e:
            timed_out = True
            rc = -1
            out = (e.stdout or "") if isinstance(e.stdout, str) else ""
            err = ((e.stderr or "") if isinstance(e.stderr, str) else "") or "TIMEOUT"

        if timed_out:
            classification = "MONGOSH_TIMEOUT"
        elif rc == 0:
            classification = "MONGOSH_CONNECTED"
        else:
            c = acq.classify_mongosh_failure(rc, out, err)
            classification = str(c.get("reason") or "MONGOSH_OTHER_ERROR")

        result["mongosh_invoked"] = True
        result["mongosh"] = {
            "rc": rc,
            "timed_out": timed_out,
            "stdout_scrubbed": acq.scrub_text(out)[:2000],
            "stderr_scrubbed": acq.scrub_text(err)[:2000],
            "classification": classification,
            "argv_shape": [
                "mongosh",
                "[REDACTED_URI]",
                "--norc",
                "--quiet",
                "--eval",
                "quit(0)",
            ],
        }

        post = acq.listener_snapshot(LOCAL_PORT, proc)
        tunnel_meta["post_attempt_snapshot"] = post
        refined = acq.refine_network_failure_reason(classification, post, pin)
        tunnel_meta["failure_refine"] = refined
        if refined.get("refined"):
            classification = str(refined.get("refined_reason"))
            result["mongosh"]["classification"] = classification
            result["mongosh"]["refined"] = True

        tunnel_meta["cleanup"] = kill_tree(proc)
        time.sleep(0.3)
        pc = verify_port_free_independent()
        result["port_27118_free_after"] = pc["free"]
        result["port_check"] = pc
        result["classification"] = classification
        result["timestamp_end_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        if classification == "MONGOSH_CONNECTED" and pc["free"]:
            result["overall"] = "PASS"
            result["reason"] = "MONGOSH_CONNECTED"
            result["discriminator"] = "HOLD_OK_THEN_MONGOSH_OK"
        elif post.get("listening") is False and post.get("proc_alive"):
            result["overall"] = "FAIL"
            result["reason"] = classification
            result["discriminator"] = "DEATH_ON_OR_AFTER_FIRST_CLIENT"
        else:
            result["overall"] = "FAIL"
            result["reason"] = classification
            result["discriminator"] = "HOLD_OK_MONGOSH_FAIL"

        write_result(result)
        print("G2B44", result["overall"], result.get("reason"), result.get("discriminator"))
        return 0 if result["overall"] == "PASS" else 1
    finally:
        if proc is not None and proc.poll() is None:
            kill_tree(proc)
        # Independent leftover check after any path
        try:
            leftover = verify_port_free_independent()
            if "port_check" not in result:
                result["port_check"] = leftover
                result["port_27118_free_after"] = leftover["free"]
                write_result(result)
        except Exception:
            pass
        if "MONGO_URL" in os.environ:
            del os.environ["MONGO_URL"]


if __name__ == "__main__":
    raise SystemExit(main())
