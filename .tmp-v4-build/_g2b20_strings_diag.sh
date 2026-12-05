#!/usr/bin/env bash
# Local ELF string extraction only — no railway invoke, no network.
set -eu
RAIL=/home/omnia/.local/share/fnm/node-versions/v26.14.0/installation/lib/node_modules/@railway/cli/bin/railway
OUT=/tmp/g2b20-diag
{
  echo "=== KEY RELATED ==="
  strings "$RAIL" | grep -E 'Using SSH key|SSH key|ssh keys|registered|identity|id_ed25519|BatchMode|StrictHostKeyChecking|proxy\.rlwy|ssh\.railway|railway\.app.*ssh' | sort -u | head -80
  echo "=== TIMEOUT RELATED ==="
  strings "$RAIL" | grep -E 'Timed out|timeout|become ready|exited before|Failed to spawn|reserve a local port|Opening SSH tunnel' | sort -u | head -80
  echo "=== SSH KEYS SUBCOMMAND HELP (no network: --help only) ==="
  "$RAIL" ssh keys --help 2>&1 || true
  echo "=== LOCAL known_hosts hosts (names only) ==="
  if [[ -f /home/omnia/.ssh/known_hosts ]]; then
    awk '{print $1}' /home/omnia/.ssh/known_hosts | tr ',' '\n' | sed 's/\[//g;s/\]:[0-9]*//g' | sort -u
  fi
  echo "=== DIFF: tunnel-not-created vs detector ==="
  echo "g2b19_elapsed_s=11.762 cli_own_exit=1 detector_wait_s=45"
  echo "conclusion_candidate=cli_internal_ssh_tunnel_readiness_timeout_before_local_listener"
} >"$OUT/strings.txt" 2>&1
echo DONE
cat "$OUT/strings.txt"
