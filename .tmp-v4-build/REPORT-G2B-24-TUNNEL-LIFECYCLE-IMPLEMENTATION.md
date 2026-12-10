# REPORT — G2B-24 Tunnel Lifecycle Implementation

Data: 2026-12-05  
Mandato: implementazione locale correzione lifecycle tunnel + test offline  
Autorizzazione: G2B-24 (locale) · **nessuna** acquisizione Production  
Baseline diagnosi: `REPORT-G2B-23-TUNNEL-LIFECYCLE-DIAGNOSIS.md`

## Verdetto

**PASS**

---

## 1. Diagnosi iniziale e soluzione applicata

### Problema (G2B-23)

`tcp_ready=true` era uno **snapshot** precedente a mongosh. Tra ready e mongosh veniva eseguito `railway variables` senza ri-validazione; mongosh poteva ricevere `ECONNREFUSED` con processo tunnel ancora vivo.

### Soluzione (G2B-24)

Nel solo `_g2b22_acquire_once.py`:

1. `build_local_uri_from_vars()` spostato **prima** dell’apertura tunnel (dopo identity; prima di `Popen(railway connect)`).
2. Nuova `pre_mongosh_tunnel_gate(proc, port)` — subito prima di mongosh:
   - processo morto → `TUNNEL_EXITED_BEFORE_MONGOSH`, `mongosh` non avviato;
   - vivo ma TCP assente → `TUNNEL_LOST_BEFORE_MONGOSH`, `mongosh` non avviato;
   - entrambi OK → `TUNNEL_USABLE_PRE_MONGOSH`, poi mongosh.
3. Evidenze in `tunnel.pre_mongosh` + entry `commands`: pid/pgid, `proc_alive`, `tcp_ok`, `timestamp_utc` — **senza** URI/password/token.
4. Un solo tentativo tunnel (`retry=false`); cleanup/`finally` invariati; aggregazioni/pin AGG/V5 non toccati.
5. Persistenza anche di `stdout_scrubbed` del tunnel (oltre stderr).

---

## 2. File modificati / creati

| File | Azione |
|------|--------|
| `.tmp-v4-build/_g2b22_acquire_once.py` | modificato |
| `.tmp-v4-build/_g2b24_tunnel_lifecycle_offline_test.py` | creato |
| `.tmp-v4-build/g2b24_offline_result.json` | artefatto test |
| `.tmp-v4-build/REPORT-G2B-24-TUNNEL-LIFECYCLE-IMPLEMENTATION.md` | questo report |

**Non modificati:** `_g2b22_agg_ro.js`, pin `EXPECT["agg"]`, V5.1.x, G2B-21, bootstrap.

---

## 3. Test offline eseguiti (realmente)

Comando: `python3 .tmp-v4-build/_g2b24_tunnel_lifecycle_offline_test.py` (WSL)  
`python3 -m py_compile` su acquire + test: **OK**

| Scenario | Esito gate | mongosh reale | mongosh simulato | Risultato |
|----------|------------|---------------|------------------|-----------|
| oneshot_listener | `TUNNEL_LOST_BEFORE_MONGOSH` (`proc_alive=true`, `tcp_ok=false`) | no | no | **PASS** |
| stable_listener | `TUNNEL_USABLE_PRE_MONGOSH` | no | sì | **PASS** |
| early_exit | `TUNNEL_EXITED_BEFORE_MONGOSH` | no | no | **PASS** |

`railway_invoked=false`, `mongosh_real_invoked=false` nel result JSON.  
Dettaglio: `.tmp-v4-build/g2b24_offline_result.json` / `/tmp/g2b24-offline/g2b24_offline_result.json`.

---

## 4. Controlli di sicurezza

| Controllo | Esito |
|-----------|--------|
| Sintassi Python (`py_compile`) | PASS |
| Nessun Railway nei test | PASS |
| Nessun mongosh reale nei test | PASS |
| Nessuna modifica aggregazioni / `_g2b22_agg_ro.js` | PASS (SHA invariato) |
| Pin `EXPECT["agg"]` invariato | PASS (`c55217c1…`) |
| Credenziali non nei log gate | PASS (solo metadati processo/TCP) |
| Cleanup `kill_owned_tree` usato nei test | PASS |
| Retry tunnel introdotto | NO (vietato; non introdotto) |
| Acquisizione Production | non eseguita |

---

## 5. SHA-256 file

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `929f53a3856cc4dd4c2fe2e8a6e040d13f2b5f30b041d0eea46ea8ff81d381f7` |
| `_g2b24_tunnel_lifecycle_offline_test.py` | `f25ecf63b44c21917ef5f44dbce133dec9fc271bd92cc029ad8e1b2519fcde80` |
| `_g2b22_agg_ro.js` (controllo non modificato) | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |

---

## 6. Limitazioni residue

- I test offline dimostrano la **coerenza del gate** (ready stale → blocco; stabile → simulazione). Non riproducono il CLI Railway reale né certificano H2/H3/H4 di G2B-23.
- Una nuova acquisizione Production richiede **nuova autorizzazione Founder** (G2B-22 consumata; G2B-24 non la abilita).
- `ALLOWLIST_CMDS` documentale `collStats` vs `$collStats` resta incoerenza descrittiva (fuori scope G2B-24).

---

## 7. Criteri di accettazione

| Criterio | Stato |
|----------|--------|
| 3/3 scenari offline PASS | sì |
| mongosh non invocato se tunnel perso/terminato | sì |
| caso stabile: solo invocazione simulata | sì |
| perimetro file rispettato | sì |
| hash e security documentati | sì |

**Verdetto finale: PASS**

STOP. Nessuna Production.
