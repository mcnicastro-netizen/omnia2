# REPORT — G2B-21B Remote Tunnel Local Remediation

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE — G2B-21B — CORREZIONE LOCALE SCRIPT REMOTE TUNNEL E TEST ISOLATI — NESSUN ACCESSO REMOTO, NESSUN TUNNEL, NESSUNA ACQUISIZIONE PRODUCTION**  

Verdetto step: **PASS**  
Railway remoto / tunnel reale / SSH relay / MongoDB / acquisizione: **NON ESEGUITI**  
G2B-21: **NON AUTORIZZATO** (invariato)

---

## 1. Perimetro

Consentito ed eseguito: correzione locale di `_g2b21_remote_tunnel_diag.py`, preservazione bozza PRE, suite isolata `G2B21_OFFLINE=1`, hash verificati, report.

Escluso: accesso Railway, tunnel Production, `ssh` verso `ssh.railway.com`, mongosh, query, acquire, `keys add`, modifica V5.1.8, commit/push.

---

## 2. Baseline G2B-21A (difetti chiusi)

| Difetto G2B-21A | Remediation |
|-----------------|-------------|
| Nessun STOP pre-tunnel se chiave non registrata | `decide_key_registration` + `return 30` / `STOP:KEY_GATE:*` **prima** di relay/tunnel |
| `ssh keys list` senza gate rc | entrambi rc≠0 → `LIST_FAILED`, `allow_tunnel=False` |
| `or True` | rimosso |
| PIPE undrained / cleanup solo PID | drain thread + `start_new_session` + `killpg` |
| mkdir all’import | `ensure_out_dir` solo in `main` |
| BatchMode + `accept-new` | **rimossi** |
| Tunnel live senza auth | gate `G2B21_ALLOW_LIVE_TUNNEL` + formula G2B-21 esatta (non armata qui) |

---

## 3. Artefatti e SHA-256

| Path | SHA-256 |
|------|---------|
| `_g2b21_remote_tunnel_diag.py` (remediato) | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` |
| `_g2b21_remote_tunnel_diag.PRE-G2B21B.py` (immutabile bozza) | `9ba93038d130358f8aabd2619f8fcdfaf25f191ba8252caf46d4349492a18f29` |
| `g2b_mongo_ro_validate_g2b21b.py` | `e3dfed1a9631455bbcfe8cb8b026bd84c24f9a1d47632e5c1070def0e81b5847` |
| `g2b21b_suite_results.tsv` | `2d1d33337c04751ba1b42ecb161f2cb87382b9cb258102ff2c4b130294504a9f` |
| Runner V5.1.8 (invariato) | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` |
| Tunnel lib V5.1.8 (invariato) | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` |

---

## 4. Comportamento del gate chiave (post-fix)

`decide_key_registration(...)` (funzione pura):

| Esito | `allow_tunnel` | Effetto in `main` |
|-------|----------------|-------------------|
| `REGISTERED` | True | prosegue (offline: mock; live: richiede ancora auth G2B-21) |
| `UNREGISTERED` | False | **STOP** immediato, tunnel non tentato |
| `AMBIGUOUS` | False | **STOP** |
| `LIST_FAILED` | False | **STOP** |

Nessun `keys add`/`remove` nel percorso.

---

## 5. Matrice test / evidenza / verdetto

Suite: `python3 .tmp-v4-build/g2b_mongo_ro_validate_g2b21b.py`  
**28 PASS / 0 FAIL / exit 0**

| Controllo | Evidenza | Verdetto |
|-----------|----------|----------|
| V5.1.8 runner/lib immutati | SHA match attesi | **PASS** |
| PRE bozza preservata | file + SHA `9ba93038…` | **PASS** |
| Nessun mkdir in header modulo | L1–40 senza `.mkdir` | **PASS** |
| Nessun BatchMode/accept-new operativo | assenti dal source | **PASS** |
| Nessun `or True` | assente | **PASS** |
| Unit LIST_FAILED | entrambi rc≠0 | **PASS** |
| Unit REGISTERED / UNREGISTERED / AMBIGUOUS | `decide_key_registration` | **PASS** |
| Offline unregistered → STOP pre-tunnel | rc=30, `attempted=false` | **PASS** |
| Offline list failed → STOP | rc=30 | **PASS** |
| Offline registered senza remoto | rc=0, no tunnel | **PASS** |
| Offline mock tunnel + cleanup group | `killpg`, cleaned | **PASS** |
| Nessun Railway/Mongo nella suite | `G2B21_OFFLINE=1` | **PASS** |

---

## 6. Conferme negative

- Tunnel Railway Production: **non** eseguito  
- `ssh` verso `ssh.railway.com`: **non** eseguito  
- `railway` CLI: **non** invocata in suite  
- mongosh / query / acquire / keys add: **non** eseguiti  
- V5.1.8: **non** modificato  

---

## 7. Idoneità a G2B-21

| Voce | Stato |
|------|-------|
| Blocco G2B-21A (gate chiave) | **chiuso nel codice** |
| Review statica post-fix | raccomandata prima di auth G2B-21 |
| Auth G2B-21 | **non concessa** da questo STEP |
| Live tunnel nel binario | bloccato senza `G2B21_ALLOW_LIVE_TUNNEL=1` + formula G2B-21 |

---

## 8. Verdetto complessivo

**PASS**

Remediation locale completa rispetto ai FAIL obbligatori G2B-21A; suite isolata verde; nessun accesso remoto.

---

## 9. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §9 (LF): `102c78a22ea170f34ef1fff9553d4e5c9115a3fa979eed7299465bd8df81a6a4`

---

## 10. STOP

Fermarsi. Non avviare G2B-21. Non creare tunnel. Non acquisire MongoDB. Attendere decisione Founder (eventuale review statica G2B-21A.1 / auth G2B-21).
