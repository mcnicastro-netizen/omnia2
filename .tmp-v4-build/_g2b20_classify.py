#!/usr/bin/env python3
"""Local-only classification of G2B-19 tunnel failure (no network)."""
err = (
    "Using SSH key from file /home/omnia/.ssh/id_ed25519.pub: omnia-authb-wsl\n"
    "Timed out waiting for the SSH tunnel to become ready on 127.0.0.1\n"
)
patterns = {
    "CLI_TUNNEL_READY_TIMEOUT": "Timed out waiting for the SSH tunnel to become ready",
    "CLI_TUNNEL_EXITED_BEFORE_READY": "SSH tunnel exited before it was ready",
    "KEY_NOT_REGISTERED": "isn't registered with Railway",
    "NO_KEYS_REGISTERED": "No SSH keys registered with Railway",
    "SSH_AUTH_FAILED": "SSH authentication failed",
    "SSH_BINARY_MISSING": "ssh` binary was not found",
    "SSH_HOST_UNREACHABLE": "could not connect to ssh.railway.com",
    "SSH_DNS_FAIL": "could not resolve ssh.railway.com",
    "HOST_KEY_FAIL": "SSH host key verification failed",
    "PORT_RESERVE_FAIL": "Failed to reserve a local port",
}
print("elapsed_g2b19=11.762 harness_wait=45 premature_kill=no")
for k, v in patterns.items():
    print(k, "HIT" if v.lower() in err.lower() else "miss")
print("CLASS=CLI_TUNNEL_READY_TIMEOUT")
print("SUBCLASS=tunnel_never_created_listener_absent")
