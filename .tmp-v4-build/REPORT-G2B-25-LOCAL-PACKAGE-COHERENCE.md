# REPORT — G2B-25 Local Package Coherence (post G2B-24)

Data: 2026-12-05  
Mandato: verifica locale di coerenza pre-esecuzione · **sola lettura** · **nessuna** Railway/Mongo/Production  
Riferimento implementazione: `REPORT-G2B-24-TUNNEL-LIFECYCLE-IMPLEMENTATION.md`  
Auth G2B-22: **non riutilizzata** · Auth G2B-24: perimetro già concluso (non estesa)

## Verdetto

**READY_FOR_NEW_AUTH**

(Nessuna acquisizione autorizzata da questo report. Serve nuova stringa Founder prima di qualsiasi Production.)

---

## 1. Percorso effettivo dei componenti

```
[ingresso consigliato]
  _g2b22_run_once.sh
       └─ python3 .tmp-v4-build/_g2b22_acquire_once.py   ← codice G2B-24
            ├─ integrity()  → pin SHA su:
            │     _g2b21e_launcher_lf.sh
            │     _g2b21_remote_tunnel_diag.py
            │     /tmp/g2b_mongo_ro_run_v5_1_8.sh          (runner)
            │     /tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py   (pin only)
            │     _g2b22_agg_ro.js
            │     scrub + railway CLI
            ├─ static_ro_gates() → check-agg + static su AGG
            ├─ verify_railway_identity()
            ├─ build_local_uri_from_vars()     ← PRIMA del tunnel (G2B-24)
            ├─ Popen(railway connect --tunnel-only -P 27118)  ← inline, 1 tentativo
            │     NOTA: tunnel_lib V5.1.8 è pin-ata ma NON invocata per il connect
            ├─ pre_mongosh_tunnel_gate()       ← IMMEDIATAMENTE prima di mongosh
            └─ mongosh + load(_g2b22_agg_ro.js)  solo se gate.ok
```

`_g2b22_bootstrap_run.py` non è nel percorso consigliato (side-effect LF); `run_once.sh` punta esplicitamente a `SCRIPT=…/_g2b22_acquire_once.py` (L6–28).

---

## 2. SHA-256 calcolati (questo step) vs G2B-24

| Componente | SHA calcolato ora | Atteso G2B-24 / EXPECT | Match |
|------------|-------------------|------------------------|-------|
| `_g2b22_acquire_once.py` | `929f53a3856cc4dd4c2fe2e8a6e040d13f2b5f30b041d0eea46ea8ff81d381f7` | report G2B-24 idem | **OK** |
| `_g2b24_tunnel_lifecycle_offline_test.py` | `f25ecf63b44c21917ef5f44dbce133dec9fc271bd92cc029ad8e1b2519fcde80` | report G2B-24 idem | **OK** |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` | EXPECT[`agg`] + G2B-24 | **OK** |
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` | EXPECT[`launcher`] | **OK** |
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | EXPECT[`diag`] | **OK** |
| `/tmp/…/run_v5_1_8.sh` | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | EXPECT[`runner`] | **OK** |
| `/tmp/…/tunnel_lib_v5_1_8.py` | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | EXPECT[`tunnel_lib`] | **OK** |
| `_g2b22_run_once.sh` | `114540e6cb58386b984eff6bbc2ef660c3098a2ae6e8d38f1440ea8184999c24` | (non in EXPECT; path corretto) | n/a |

Nota sul prompt Founder: la stringa acquire con `…dd2c4fe2…` è un **refuso tipografico**; il valore corretto (G2B-24 + disco) è `…dd4c2fe2…`.

Pin AGG in `EXPECT["agg"]` (L42) = SHA file AGG attuale → **invariato**.

Scrub/CLI: non ricalcolati in questo step (path fuori workspace Windows / vincolo offline). Coerenza con `EXPECT` già attestata da `g2b22_result.json` → `integrity.checks.scrub/cli=true` e `observed` uguali a EXPECT. **Non bloccante** per la coerenza del codice G2B-24.

---

## 3. Esito verifiche richieste

| # | Verifica | Tipo prova | Esito |
|---|----------|------------|-------|
| 1 | Percorso launcher → acquire → runner/tunnel | statica | **PASS** — `run_once.sh` → acquire; runner/tunnel_lib pin in `integrity()`; connect **inline** in acquire |
| 2 | Codice G2B-24 effettivamente richiamato | statica + SHA | **PASS** — SHA acquire = G2B-24; `run_once` punta a quel path |
| 3 | Coerenza SHA componenti usati | statica | **PASS** (tabella §2) |
| 4 | `railway variables` prima del tunnel | statica L618–672 | **PASS** — `build_local_uri_from_vars` poi `Popen(connect)` |
| 5 | `pre_mongosh_tunnel_gate` subito prima di mongosh | statica L735–787 | **PASS** — gate L736; `subprocess.run(["mongosh"…])` solo dopo `if not gate.ok: return` |
| 6 | EXITED/LOST bloccano mongosh | statica L754–777 | **PASS** — `mongosh=False`, `mongosh_invoked=False`, return 1 |
| 7 | No retry; cleanup su errore | statica | **PASS** — `retry: False`, `attempts: 1`; `kill_owned_tree` su gate fail / tunnel fail / acquire fail + `finally` L892 |
| 8 | Coerenza test offline ↔ codice | artefatto G2B-24 (non rieseguito) | **PASS** — `g2b24_offline_result.json` all_ok; gate reasons allineate a `pre_mongosh_tunnel_gate` |
| 9 | AGG + pin invariati | statica + SHA | **PASS** |

---

## 4. Discrepanze / residui (non bloccanti)

| Voce | Gravità | Nota |
|------|---------|------|
| `ALLOWLIST_CMDS` ancora descrive `collStats` comando (L69) | documentale | Non influenza i gate (G2B-22C); operativo = `$collStats` in AGG |
| `tunnel_lib` pin-ata ma non usata per connect | by design | Connect è inline; pin resta controllo integrità artefatto V5.1.8 |
| Bootstrap LF-rewrite ancora presente | operativo | Non usare bootstrap; ingresso = `run_once.sh` o acquire diretto |
| Refuso SHA nel testo prompt (`dd2c4` vs `dd4c2`) | testuale | Disco e report G2B-24 corretti |

Nessuna incongruenza **bloccante** sul percorso G2B-24.

---

## 5. Prove statiche vs test offline

| Fonte | Cosa prova | Eseguita in G2B-25? |
|-------|------------|---------------------|
| Ispezione codice + SHA | integrazione gate, ordine variables→tunnel→gate→mongosh, pin | **Sì** (questo step) |
| `g2b24_offline_result.json` | 3 scenari mock gate (oneshot/stable/early_exit) | **No riesecuzione** — usato come evidenza già registrata G2B-24 PASS |
| Railway / mongosh / tunnel | — | **Non eseguiti** (vietati) |

---

## 6. Conclusione operativa

Il pacchetto locale post-G2B-24 è **coerente**: il gate è nel percorso di esecuzione richiamato da `_g2b22_run_once.sh` / `_g2b22_acquire_once.py`, gli SHA critici combaciano, AGG/pin invariati, fail-closed e cleanup risultano presenti nel codice.

**READY_FOR_NEW_AUTH**

Prossimo passo (Founder): nuova autorizzazione esplicita se si vuole un tentativo Production controllato. G2B-25 **non** autorizza né esegue Production.

STOP.
