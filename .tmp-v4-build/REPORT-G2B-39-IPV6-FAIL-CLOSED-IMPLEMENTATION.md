# REPORT — G2B-39 IPv6 Wildcard Fail-Closed Implementation

Data: 2026-12-05  
Autorizzazione: Founder G2B-39 IPv6 wildcard (implementazione locale mirata)  
Riferimento review: `REPORT-G2B-39-IPV6-WILDCARD-REVIEW.md`  
Ambito: **solo** `::` → non verificabile · **nessuna** Production / Railway / tunnel / mongosh reale

## Verdetto

**PASS**

`::` non è più dichiarato compatibile con `127.0.0.1` per ipotesi dual-stack.  
Gate → `TUNNEL_LISTENER_AF_UNVERIFIABLE` · mongosh non invocabile · suite offline senza regressioni (T01–T17 + T05W).

---

## 1. Diff limitato (file autorizzati)

| File | Modificato? | Cosa |
|------|-------------|------|
| `_g2b22_acquire_once.py` | **sì** | ramo `host in ("::",)` → `ipv4_loopback_compatible=None`, reason `ipv6_wildcard_dualstack_unproven` |
| `_g2b38_e2e_offline_suite.py` | **sì** | `test_af_matrix["::"]=None` + test **T05W** |
| `_g2b38_fake_tunnel_helpers.py` | **no** | non necessario |
| `_g2b22_run_once.sh` | **solo pin** | `EXPECTED_ACQUIRE_SHA` aggiornato allo SHA acquire post-fix; stringa auth **invariata** |
| AGG / pin `/tmp/g2b_mongo_ro_*` / launcher storico | **no** | intoccati |

### Patch acquire (comportamento)

Prima: `ipv4_loopback_compatible=True`, reason `ipv6_wildcard_assumed_dualstack`.  
Dopo: `ipv4_loopback_compatible=None`, reason `ipv6_wildcard_dualstack_unproven`.  

Il gate esistente (già fail-closed su `None`) emette `TUNNEL_LISTENER_AF_UNVERIFIABLE` e non avvia mongosh.  
Nessuna probe TCP / dual-stack connect introdotta.

---

## 2. Test mirato T05W — verificato

| Voce | Valore (eseguito) |
|------|-------------------|
| ID | `T05W` |
| Input | riga `ss` `:::27118` → parse `local_address=::` |
| `ipv4_loopback_compatible` | `null` / `None` |
| `address_reason` | `ipv6_wildcard_dualstack_unproven` |
| Gate reason | `TUNNEL_LISTENER_AF_UNVERIFIABLE` |
| `mongosh_sim` | **0** |
| Esito | **PASS** |

---

## 3. Suite offline preesistente — verificato

Esecuzione: `python3 _g2b38_e2e_offline_suite.py`

| Voce | Risultato |
|------|-----------|
| T01–T17 | tutti **PASS** (nessuna regressione) |
| T05W (nuovo) | **PASS** |
| Totale | **18 PASSED / 0 FAILED** |
| Artefatto | `g2b39_e2e_result.json` |

AF matrix `::` (post-fix): `compatible=None`, `expect=None`, `ok=True`.  
Altri casi IP invariati di policy: `127.0.0.1`/`0.0.0.0`/`*` → True; `::1` → False (T05 PASS `AF_MISMATCH`).

T15 (no TCP probe) **PASS**.

---

## 4. SHA-256 prima / dopo

| File | Prima (baseline G2B-39 / pre-intervento) | Dopo |
|------|------------------------------------------|------|
| `_g2b22_acquire_once.py` | `a93257b52cd293b0be22b5b6cd5dd0c1192a1e404028cdd8af362ee70237cd0f` | `d861d62c2dfda178fac6b23ff4d12ff1beb952b2acba21616c3d86ab38c8cb0e` |
| `_g2b38_e2e_offline_suite.py` | `c78a92cc4025856a65b01721b1e377c3b1f4072042023a869fc1d63fbf844edf` | `0087f0da764c39f9812d0c9506cd503d3e220ac0f24fcb0f3673b641caf622ed` |
| `_g2b38_fake_tunnel_helpers.py` | `41cc36e052d5606d2b788ccf66dfcf06e23941c1f25d842f91629f515626b557` | **invariato** `41cc36e052d5606d2b788ccf66dfcf06e23941c1f25d842f91629f515626b557` |
| `_g2b22_run_once.sh` (pin only) | `ba6acba43fc96906aa39fcb012bc0b83d4871123d6d0ed2fcea81b5861d5421a` | `35da8f2f2fc9f9bb60b837c4d5c13fec09d8a54ec9d08eda50481a6b46f9c5fe` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` | **invariato** |

Pin run_once: `EXPECTED_ACQUIRE_SHA="d861d62c2dfda178fac6b23ff4d12ff1beb952b2acba21616c3d86ab38c8cb0e"`.

---

## 5. Criteri di accettazione

| Criterio | Esito |
|----------|--------|
| `::` non più compatibile per supposizione | **PASS** (verificato) |
| Gate `TUNNEL_LISTENER_AF_UNVERIFIABLE` | **PASS** (T05W) |
| Mongosh non invocato (`mongosh_sim=0`) | **PASS** (T05W) |
| Suite senza regressioni | **PASS** (T01–T17) |
| Nessun file fuori perimetro di prodotto (AGG/pin/auth/launcher storico) | **PASS** |
| Pin `run_once` aggiornato solo per coerenza SHA acquire | documentato (necessario; auth string invariata) |

---

## 6. Limiti (non verificati / fuori scope)

- Non dimostrato il comportamento OS reale di un socket `::` + `IPV6_V6ONLY=1` in Production (non richiesto; fail-closed evita la necessità).
- Nessuna esecuzione Railway / tunnel / mongosh reale (conforme).
- Helpers non modificati: il caso `::` è coperto da parse fixture + gate mock (sufficiente e mirato).

---

## 7. Sicurezza

Nessun comando Railway, nessun tunnel, nessun mongosh reale, nessuna query MongoDB, nessun deploy.

**STOP.** Attendere review Founder. Nessun ampliamento.
