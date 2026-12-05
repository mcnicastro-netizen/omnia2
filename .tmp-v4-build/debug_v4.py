#!/usr/bin/env python3
import subprocess, os, pathlib

print("=== static ===")
print(subprocess.check_output(["python3","/tmp/g2b_mongo_ro_agg_static_check_v4.py","/tmp/g2b_mongo_ro_agg_v4.js"], text=True))

print("=== runner ===")
env = os.environ.copy()
env["G2B_MODE"] = "local"
env["G2B_STATUS_FIXTURE"] = "/tmp/g2b-mongo-fixtures-v4/ok.json"
p = subprocess.run(["bash","/tmp/g2b_mongo_ro_run_v4.sh"], capture_output=True, text=True, env=env)
print("rc", p.returncode)
print("stdout:", p.stdout)
print("stderr:", p.stderr)

t = pathlib.Path("/tmp/g2b-mongo-v4/suite_transcript.txt").read_text(encoding="utf-8", errors="replace")
# extract runner_local_ok section
start = t.find("=== TEST runner_local_ok ===")
end = t.find("=== TEST runner_local_flag ===")
print("=== transcript section ===")
print(t[start:end])
start = t.find("=== TEST runner_local_reject_mkox ===")
end = t.find("=== TEST runner_local_reject_two_prod_empty ===")
print("=== mkox section ===")
print(t[start:end])
