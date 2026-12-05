# REPORT — G2B-21C Remote Tunnel Acceptance Verification

Data: 2026-12-04  
Mandato: accettazione tecnica indipendente post-G2B-21B (verifica codice finale + evidenze)  
Checkpoint ingresso: `.tmp-v4-build/REPORT-G2B-21B-REMOTE-TUNNEL-LOCAL-REMEDIATION.md`  

Verdetto tecnico script: **APPROVABILE**  
Autorizzazione Founder G2B-21 (tunnel Production): **NON CONCESSA**  
Tunnel Railway / SSH relay / MongoDB / acquisizione: **NON ESEGUITI** in questo STEP

---

## 1. Metodo

| Attività | Eseguita |
|----------|----------|
| Lettura integrale `_g2b21_remote_tunnel_diag.py` (versione remediata) | sì |
| Confronto vs difetti G2B-21A | sì |
| Tracciamento di **tutti** i percorsi a `Popen` | sì |
| Verifica hash indipendente (`sha256sum`) | sì |
| Conteggio TSV suite G2B-21B | sì (28/28) |
| Re-run suite offline isolata | sì · **28 PASS / 0 FAIL / exit 0** |
| Railway / tunnel Production / mongosh | **no** |

---

## 2. Hash indipendenti (verificati ora)

| Artefatto | SHA-256 osservato | Match report G2B-21B |
|-----------|-------------------|----------------------|
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | **sì** |
| `.PRE-G2B21B.py` | `9ba93038d130358f8aabd2619f8fcdfaf25f191ba8252caf46d4349492a18f29` | **sì** |
| `g2b_mongo_ro_validate_g2b21b.py` | `e3dfed1a9631455bbcfe8cb8b026bd84c24f9a1d47632e5c1070def0e81b5847` | **sì** |
| Runner V5.1.8 | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | **sì / invariato** |
| Tunnel lib V5.1.8 | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | **sì / invariato** |
| `g2b21b_suite_results.tsv` | `d2d9694a473dec94fbe84b5023c6a2d23c245dacce7e72478506b981d9f66814` | aggiornato dal re-run G2B-21C (contenuto ancora 28/0) |

---

## 3. Chiusura difetti G2B-21A sul codice finale

| Difetto G2B-21A | Evidenza nel codice finale | Chiuso? |
|-----------------|----------------------------|---------|
| B1 STOP chiave prima del tunnel | L453–L487: se non `(REGISTERED ∧ allow_tunnel)` → persist + `return 30` · **nessun** path successivo senza return | **SÌ** |
| A3 rc `ssh keys list` | L194–L201 `LIST_FAILED` se entrambi rc≠0; allow_tunnel False | **SÌ** |
| Ambiguità / commento assente | L221–L223, L273–L280, L281–L288 → non REGISTERED | **SÌ** |
| `or True` | assente (re-check source + suite) | **SÌ** |
| mkdir import | header L1–40 senza `.mkdir`; solo `ensure_out_dir` in `main` L344 | **SÌ** |
| BatchMode / accept-new | assenti dal source | **SÌ** |
| PIPE undrained | `_drain_pipe` thread L322–L330, L759–L762, L839–L842 | **SÌ** |
| Cleanup solo PID | `kill_owned_tree` + `killpg` L291–L319; `start_new_session=True` L757/L837; `finally` L806–L808, L932–L934 | **SÌ** |

---

## 4. Tutti i percorsi verso `Popen`

Nel file esistono **esattamente due** `subprocess.Popen`:

### P1 — mock offline (L751)
- Argv: `python3 -c <listener locale>` · **non** `railway`
- Precondizioni: `G2B21_OFFLINE=1` **e** key gate REGISTERED **e** `G2B21_MOCK_TUNNEL=1`
- Se key gate fallisce → `return 30` a L487 · **P1 irraggiungibile**

### P2 — `railway connect … --tunnel-only` (L831)
- Unico tentativo Railway tunnel
- Precondizioni cumulative:
  1. key gate REGISTERED ∧ allow_tunnel (altrimenti L487)
  2. `offline == False` (altrimenti esce in `_offline_post_key_path` L491–L494)
  3. relay TCP non FAIL (altrimenti L623–L624)
  4. porta 27118 libera (altrimenti L649–L650)
  5. `G2B21_ALLOW_LIVE_TUNNEL == "1"` **e** `G2B21_LIVE_AUTH` == formula G2B-21 esatta (altrimenti L687–L688 `STOP:G2B21_AUTH_REQUIRED`)
- Solo allora `return _run_one_tunnel(...)` → P2

**Conclusione:** non esiste percorso che raggiunga P2 (tunnel Railway) con chiave non registrata/ambigua/list-failed. Il gate è materiale (early `return`), non solo documentale.

---

## 5. Blocco live tunnel (non aggirabile casualmente)

Nota nomenclatura: non è il flag runner `G2B_LIVE_EXEC`. È il doppio braccio:

- `G2B21_ALLOW_LIVE_TUNNEL=1`
- `G2B21_LIVE_AUTH` = formula letterale G2B-21

Assenza/mismatch → L662–L688, **return 31**, P2 non chiamato.

Bypass richiederebbe impostare **entrambi** gli env con la formula Founder corretta: non è un default, non è deducibile da `G2B_LIVE_EXEC` del runner V5.1.8.

---

## 6. Suite 28/28

| Fonte | Risultato |
|-------|-----------|
| TSV storico G2B-21B (lettura) | 28 righe ok=1 |
| Re-run indipendente G2B-21C | `SUMMARY PASS=28 FAIL=0 TOTAL=28` · `EXIT=0` |
| Evidenze chiave re-run | `offline_unregistered_stops_before_tunnel rc=30`; mock cleanup `pgid` cleaned |

---

## 7. Matrice accettazione

| ID | Controllo | Evidenza | Verdetto |
|----|-----------|----------|----------|
| C1 | Gate chiave STOP materiale | L453–487 return 30 | **PASS** |
| C2 | Nessun Popen railway senza REGISTERED | CFG §4 | **PASS** |
| C3 | Live tunnel dual-arm | L655–688 | **PASS** |
| C4 | Process group + drain | L291–330, 751–842 | **PASS** |
| C5 | Target SoT hard-coded in argv P2 | L814–825 | **PASS** |
| C6 | V5.1.8 invariato | hash indipendenti | **PASS** |
| C7 | Suite 28/28 riproducibile offline | re-run exit 0 | **PASS** |
| C8 | Nessun remoto in G2B-21C | perimetro rispettato | **PASS** |
| R1 | Euristica testo `keys list` | ancora best-effort; fail-closed | **PASS CON LIMITAZIONE** (residuo documentato) |

---

## 8. Residui accettati (non bloccanti per APPROVABILE tecnico)

1. Il riconoscimento REGISTERED resta basato su parsing testuale dell’output CLI (fail-closed su non-chiaro).  
2. Il percorso P2 resta nel binario per una futura auth G2B-21; oggi è disarmato.  
3. Campo JSON `fase` ancora etichettato `G2B-21B` nel persist (cosmetico).

---

## 9. Decisione

| Domanda | Risposta |
|---------|----------|
| I difetti G2B-21A decisivi sono chiusi nel codice finale? | **Sì** (verificato) |
| Script tecnicamente **APPROVABILE** per una futura auth G2B-21? | **Sì** |
| Autorizzazione G2B-21 concessa? | **No** |
| Si può avviare il tunnel ora? | **No** — serve auth Founder G2B-21 esplicita |

---

## 10. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §10 (LF): `c0a28c91ef435ee5dc2d026ad49d0f6ca667ca73084497891b2ac1e28ad08746`

---

## 11. STOP

G2B-21C concluso. Non avviare tunnel. Non acquisire MongoDB. Attendere decisione Founder su eventuale autorizzazione G2B-21.
