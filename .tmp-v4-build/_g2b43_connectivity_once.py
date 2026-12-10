#!/usr/bin/env python3
"""G2B-43 prepared ONE-SHOT remote connectivity operator — NOT acquire.

LOCAL_LIMIT package: owner pin + stability + refine + scrub_text from acquire.
DO NOT RUN without a distinct Founder auth for remote connectivity.
No AGG, no queries, no document reads.
"""
from __future__ import annotations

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
RAIL = Path(
    "/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/"
    "lib/node_modules/@railway/cli/bin/railway"
)
PROJECT_ID = "1b31e62e-7ba7-4082-b643-72d221ee7fbe"
PROJECT_NAME = "omnia-api"
ENV_NAME = "production"
ENV_ID = "4d1606dc-6676-4b09-b088-7fececcd475b"
MONGO_NAME = "MongoDB"
MONGO_ID = "687fe570-6b09-40e5-957e-7fac91f5c93e"
LOCAL_PORT = 27118
OUT = Path("/tmp/g2b43-connectivity")
RESULT = OUT / "g2b43_result.json"


def load_acq():
    spec = importlib.util.spec_from_file_location("g2b22_acq_lib", ACQ_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def kill_tree(proc: subprocess.Popen) -> dict:
    if proc is None:
        return {"cleaned": False, "reason": "no_proc"}
    if proc.poll() is not None:
        return {"cleaned": True, "reason": "already_exited", "pid": proc.pid}
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except Exception as e:
        return {"cleaned": False, "reason": f"killpg_err:{type(e).__name__}", "pid": proc.pid}
    deadline = time.time() + 5
    while time.time() < deadline:
        if proc.poll() is not None:
            return {"cleaned": True, "reason": "terminated", "pid": proc.pid, "pgid": proc.pid}
        time.sleep(0.1)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        pass
    try:
        proc.wait(timeout=3)
    except Exception:
        pass
    return {"cleaned": True, "reason": "killed", "pid": proc.pid, "pgid": proc.pid}


def port_busy(acq) -> bool:
    return bool(acq.port_listening(LOCAL_PORT))


def classify_mongosh(acq, rc: int | None, stdout: str, stderr: str, timed_out: bool) -> str:
    if timed_out:
        return "MONGOSH_TIMEOUT"
    c = acq.classify_mongosh_failure(rc or 1, stdout or "", stderr or "")
    return str(c.get("reason") or "MONGOSH_OTHER_ERROR")


def build_uri_from_vars(acq) -> tuple[str | None, str]:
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
            f"mongodb://{u}:{pw}@127.0.0.1:{LOCAL_PORT}/?authSource={auth_db}",
            "from_user_pass",
        )
    return None, "NO_CREDS"


def main() -> int:
    # Hard stop unless explicit remote auth env is set by Founder-authorized launcher.
    if os.environ.get("G2B43_REMOTE_CONNECTIVITY") != "1":
        print("STOP:G2B43_REMOTE_NOT_ARMED")
        return 90

    OUT.mkdir(parents=True, exist_ok=True)
    os.chmod(OUT, 0o700)
    acq = load_acq()
    result: dict = {
        "fase": "G2B-43-REMOTE",
        "auth": "REQUIRES_DISTINCT_FOUNDER_AUTH",
        "acquire_invoked": False,
        "agg_invoked": False,
        "query_documents": False,
        "retry": False,
        "attempts_tunnel": 1,
        "attempts_mongosh": 1,
        "hold_without_mongosh_s": float(os.environ.get("G2B43_HOLD_S", "12")),
    }
    hold_s = float(result["hold_without_mongosh_s"])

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
        "mongo_id_match": bool(mongo and mongo[0].get("id") == MONGO_ID),
        "mkox_present": bool(mkox),
        "mkox_selected": False,
    }
    result["identity"] = identity
    if not identity["mongo_id_match"]:
        result["overall"] = "FAIL"
        result["reason"] = "IDENTITY_MONGO_MISMATCH"
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 14

    if port_busy(acq):
        result["overall"] = "FAIL"
        result["reason"] = "LOCAL_PORT_BUSY"
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 18

    uri, uri_src = build_uri_from_vars(acq)
    result["creds_source"] = uri_src
    result["creds_ok"] = bool(uri)
    if not uri:
        result["overall"] = "FAIL"
        result["reason"] = f"CREDS_{uri_src}"
        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 20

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
    buckets_out: list[str] = []
    buckets_err: list[str] = []
    proc = None
    pin = None
    try:
        proc = subprocess.Popen(
            tunnel_argv,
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
            if acq.port_listening(LOCAL_PORT):
                listen_ok = True
                break
            time.sleep(0.3)

        tunnel_meta = {
            "owned_pid": proc.pid,
            "listen_ready": listen_ok,
            "elapsed_s_to_ready": round(time.time() - t0, 3),
            "early_exit_rc": proc.poll(),
            "stdin_mode": "DEVNULL",
            "stdout_scrubbed": acq.scrub_text("".join(buckets_out))[:2000],
            "stderr_scrubbed": acq.scrub_text("".join(buckets_err))[:2000],
        }
        result["tunnel"] = tunnel_meta
        if not listen_ok:
            tunnel_meta["cleanup"] = kill_tree(proc)
            result["overall"] = "FAIL"
            result["reason"] = "TUNNEL_NOT_READY"
            RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            return 1

        gate = acq.pre_mongosh_tunnel_gate(proc, LOCAL_PORT)
        tunnel_meta["pre_mongosh"] = gate
        if not gate.get("ok"):
            tunnel_meta["cleanup"] = kill_tree(proc)
            result["overall"] = "FAIL"
            result["reason"] = str(gate.get("reason"))
            result["mongosh_invoked"] = False
            RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            return 1

        pin = acq.pin_listener_from_gate(gate)
        tunnel_meta["listener_pin"] = pin
        stable = acq.wait_stable_listener(LOCAL_PORT, pin, stable_ms=400, proc=proc)
        tunnel_meta["listener_stability"] = {
            k: stable.get(k)
            for k in ("ok", "reason", "stable_ms_required", "stable_ms_observed", "samples", "tcp_probe_used")
        }
        if not stable.get("ok"):
            tunnel_meta["cleanup"] = kill_tree(proc)
            result["overall"] = "FAIL"
            result["reason"] = str(stable.get("reason"))
            result["mongosh_invoked"] = False
            RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            return 1

        # Discriminator: hold without mongosh, sampling owner every 100ms.
        hold_samples = []
        hold_t0 = time.time()
        child_died_during_hold = False
        while time.time() - hold_t0 < hold_s:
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
            "tail": hold_samples[-5:],
        }
        if child_died_during_hold:
            tunnel_meta["post_attempt_snapshot"] = acq.listener_snapshot(LOCAL_PORT, proc)
            tunnel_meta["cleanup"] = kill_tree(proc)
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = "TUNNEL_SSH_CHILD_EXITED_DURING_HOLD"
            result["discriminator"] = "SPONTANEOUS_CHILD_DEATH"
            RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            try:
                STAGING.joinpath("g2b43_result.json").write_text(
                    json.dumps(result, indent=2) + "\n", encoding="utf-8"
                )
            except OSError:
                pass
            print("G2B43 FAIL SPONTANEOUS_CHILD_DEATH")
            return 1

        pin_assert = acq.assert_pinned_listener(LOCAL_PORT, pin, proc)
        recheck = acq.pre_mongosh_tunnel_gate(proc, LOCAL_PORT)
        tunnel_meta["pre_mongosh_pin_assert"] = pin_assert
        tunnel_meta["pre_mongosh_recheck"] = {
            k: recheck.get(k)
            for k in ("ok", "reason", "listener_owner_pid", "owner_relation", "monotonic_ms")
        }
        if not pin_assert.get("ok") or not recheck.get("ok"):
            tunnel_meta["cleanup"] = kill_tree(proc)
            result["mongosh_invoked"] = False
            result["overall"] = "FAIL"
            result["reason"] = str(
                pin_assert.get("reason") if not pin_assert.get("ok") else recheck.get("reason")
            )
            RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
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

        classification = classify_mongosh(acq, rc, out, err, timed_out)
        result["mongosh_invoked"] = True
        result["mongosh"] = {
            "rc": rc,
            "timed_out": timed_out,
            "stdout_scrubbed": acq.scrub_text(out)[:2000],
            "stderr_scrubbed": acq.scrub_text(err)[:2000],
            "classification": classification,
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
        leftover = port_busy(acq)
        result["port_27118_free_after"] = not leftover
        result["classification"] = classification

        if classification == "MONGOSH_CONNECTED" or (
            rc == 0 and not timed_out and "econnrefused" not in (err or "").lower()
        ):
            # classify_mongosh_failure may not emit CONNECTED — treat rc0 as connected
            if rc == 0 and not timed_out:
                result["overall"] = "PASS"
                result["reason"] = "MONGOSH_CONNECTED"
                result["discriminator"] = "HOLD_OK_THEN_MONGOSH_OK"
            else:
                result["overall"] = "FAIL"
                result["reason"] = classification
                result["discriminator"] = "HOLD_OK_MONGOSH_FAIL"
        else:
            result["overall"] = "FAIL"
            result["reason"] = classification
            if post.get("listening") is False and post.get("proc_alive"):
                result["discriminator"] = "DEATH_ON_OR_AFTER_FIRST_CLIENT"
            else:
                result["discriminator"] = "HOLD_OK_MONGOSH_FAIL_LISTENER_STATE_SEE_SNAPSHOT"

        RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        try:
            STAGING.joinpath("g2b43_result.json").write_text(
                json.dumps(result, indent=2) + "\n", encoding="utf-8"
            )
            os.chmod(STAGING / "g2b43_result.json", 0o600)
        except OSError:
            pass
        print("G2B43", result["overall"], result.get("reason"), result.get("discriminator"))
        return 0 if result["overall"] == "PASS" else 1
    finally:
        if proc is not None and proc.poll() is None:
            kill_tree(proc)
        if "MONGO_URL" in os.environ:
            del os.environ["MONGO_URL"]


if __name__ == "__main__":
    raise SystemExit(main())
