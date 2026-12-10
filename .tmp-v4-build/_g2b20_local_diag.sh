#!/usr/bin/env bash
# G2B-20 local-only diagnosis. NO railway network invoke. NO connect. NO mongosh.
set -eu
OUT=/tmp/g2b20-diag
mkdir -p "$OUT"
chmod 700 "$OUT"
RAIL=/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway
{
  echo "=== INTEGRITY ==="
  sha256sum /tmp/g2b_mongo_ro_run_v5_1_7.sh "$RAIL" /tmp/g2b_mongo_ro_scrub_v5_1_4.py 2>/dev/null || true
  echo "=== SSH BINARIES ==="
  command -v ssh || echo "ssh_MISSING"
  command -v ssh-keygen || echo "ssh-keygen_MISSING"
  command -v ssh-add || echo "ssh-add_MISSING"
  ls -la "$(command -v ssh 2>/dev/null || true)" 2>/dev/null || true
  ssh -V 2>&1 || true
  echo "=== SSH KEY FILES (names/perms only; no content) ==="
  ls -la /home/omnia/.ssh 2>/dev/null || echo "no_.ssh"
  # fingerprint only, never private key material
  if [[ -f /home/omnia/.ssh/id_ed25519.pub ]]; then
    ssh-keygen -lf /home/omnia/.ssh/id_ed25519.pub 2>&1 || true
    # comment/label only from .pub
    awk '{print "pub_comment="$NF}' /home/omnia/.ssh/id_ed25519.pub 2>/dev/null || true
  else
    echo "id_ed25519.pub_MISSING"
  fi
  if [[ -f /home/omnia/.ssh/id_ed25519 ]]; then
    echo "id_ed25519_private_present=yes"
    ls -la /home/omnia/.ssh/id_ed25519 | awk '{print "priv_mode="$1" owner="$3}'
  else
    echo "id_ed25519_private_present=no"
  fi
  echo "=== SSH CONFIG (sanitized: Host/HostName/IdentityFile/User only names) ==="
  if [[ -f /home/omnia/.ssh/config ]]; then
    # print only directive keys and non-secret values; redact HostName IPs partially
    grep -E '^(Host|HostName|IdentityFile|User|Port|IdentitiesOnly|PreferredAuthentications)\b' /home/omnia/.ssh/config 2>/dev/null \
      | sed -E 's/(HostName[[:space:]]+)[0-9.]+/\1[REDACTED_IP]/' \
      | sed -E 's/(HostName[[:space:]]+)[A-Za-z0-9._-]+\.[A-Za-z0-9._-]+/\1[REDACTED_HOST]/' \
      || true
  else
    echo "ssh_config_absent"
  fi
  echo "=== AGENT ==="
  echo "SSH_AUTH_SOCK_set=$([ -n "${SSH_AUTH_SOCK:-}" ] && echo yes || echo no)"
  ssh-add -l 2>&1 | sed 's/[A-Za-z0-9+/=]\{20,\}/[REDACTED]/g' || true
  echo "=== LOCAL PORT 27118 ==="
  ss -ltn 2>/dev/null | grep -E ':27118\b' || echo "port_27118_free"
  echo "=== RAILWAY CONNECT HELP (local --help only) ==="
  "$RAIL" connect --help 2>&1 || true
  echo "=== RAILWAY SSH HELP (local --help only) ==="
  "$RAIL" ssh --help 2>&1 || true
  echo "=== STRINGS tunnel/timeout from CLI (local file read) ==="
  # strings on ELF — local filesystem only, no network
  strings "$RAIL" 2>/dev/null | grep -E 'Timed out waiting for the SSH tunnel|tunnel-only|SSH tunnel|ssh tunnel|become ready' | head -40 || true
  echo "=== PROXY/ENV (names only) ==="
  env | grep -E '^(HTTP|HTTPS|ALL|NO)_PROXY=' | sed -E 's/=.*/=set/' || echo "no_proxy_env"
  echo "=== NET LOCAL ==="
  # no remote probes; just show default route presence
  ip route show default 2>/dev/null | sed -E 's/via [0-9.]+/via [REDACTED]/; s/dev [^ ]+/dev [IFACE]/' || true
} >"$OUT/diag.txt" 2>&1
echo "WROTE $OUT/diag.txt"
wc -l "$OUT/diag.txt"
