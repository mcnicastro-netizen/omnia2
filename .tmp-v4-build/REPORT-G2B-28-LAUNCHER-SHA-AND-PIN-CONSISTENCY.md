# REPORT — G2B-28 Launcher SHA and G2B-22 Pin Consistency

Data: 2026-12-05  
Mandato: verifica locale SHA launcher LF (G2B-27) vs pin operativi · **sola lettura** · **nessuna** Production  
Riferimenti: REPORT-G2B-25, REPORT-G2B-27

## Verdetto

**READY_FOR_NEW_AUTH**

(Nessuna acquisizione autorizzata da questo report.)

---

## 1. Percorso effettivo

```
_g2b22_run_once.sh          ← ingresso G2B-22 (LF, SHA 9cd2abba…)
  └─ python3 _g2b22_acquire_once.py
       ├─ integrity() pin su:
       │     _g2b21e_launcher_lf.sh     ← EXPECT["launcher"]  (NON run_once)
       │     _g2b21_remote_tunnel_diag.py
       │     /tmp/g2b_mongo_ro_run_v5_1_8.sh
       │     /tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py
       │     _g2b22_agg_ro.js
       │     scrub + railway CLI
       ├─ build_local_uri_from_vars()
       ├─ Popen(railway connect …)      ← inline (tunnel_lib solo pin)
       ├─ pre_mongosh_tunnel_gate()
       └─ mongosh + load(_g2b22_agg_ro.js)
```

Ambiguità: **nessuna**. `EXPECT["launcher"]` punta a `_g2b21e_launcher_lf.sh` (L34–38, L270), non a `_g2b22_run_once.sh`.

---

## 2. SHA calcolati (questo step)

| File | SHA-256 |
|------|---------|
| `_g2b22_run_once.sh` (LF) | `9cd2abbac4273d06d04b72c3d1cef9c7b4127f6b809eea3bed0e1e6624b14cde` |
| `_g2b22_acquire_once.py` | `929f53a3856cc4dd4c2fe2e8a6e040d13f2b5f30b041d0eea46ea8ff81d381f7` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| `_g2b21e_launcher_lf.sh` | `69b0823a791e6adf036765f3114014387adf910a1541e722c6cce06efe4c0223` |
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` |
| runner V5.1.8 | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` |
| tunnel_lib V5.1.8 | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` |

---

## 3. Riferimenti allo SHA del launcher `_g2b22_run_once.sh`

| SHA | Dove | Natura | Impatto operativo |
|-----|------|--------|-------------------|
| `114540e6…` (CRLF) | REPORT-G2B-22A/22B/25/26/27 | **documentale** | nessuno sul runtime |
| `9cd2abba…` (LF) | REPORT-G2B-27; disco attuale | **documentale** (+ file reale) | nessuno come pin in acquire |
| — | `_g2b22_acquire_once.py` `EXPECT` | **assente** | acquire **non** confronta SHA di `run_once.sh` |
| — | allowlist JSON | **assente** | solo `agg_sha` + comandi documentali |

**Conclusione:** nessun controllo operativo richiede il vecchio SHA CRLF. Il cambio LF **non** può far fallire `integrity()`.

---

## 4. Controlli d’integrità operativi (pin)

| Chiave EXPECT | File effettivo | Atteso (EXPECT L37–45) | Effettivo (calcolato) | Natura | Esito |
|---------------|----------------|------------------------|------------------------|--------|-------|
| `launcher` | `_g2b21e_launcher_lf.sh` L34 | `69b0823a…` | `69b0823a…` | operativo L270 | **PASS** |
| `diag` | `_g2b21_remote_tunnel_diag.py` | `447e50ac…` | `447e50ac…` | operativo L271 | **PASS** |
| `runner` | `/tmp/g2b_mongo_ro_run_v5_1_8.sh` | `6047fe32…` | `6047fe32…` | operativo L272 | **PASS** |
| `tunnel_lib` | `/tmp/g2b_mongo_ro_tunnel_lib_v5_1_8.py` | `9a0ce3c8…` | `9a0ce3c8…` | operativo L273 | **PASS** |
| `agg` | `_g2b22_agg_ro.js` | `c55217c1…` | `c55217c1…` | operativo L274 | **PASS** |
| `run_once` | `_g2b22_run_once.sh` | *(nessun pin)* | `9cd2abba…` | non pinato | n/a — **OK** |

AGG vs G2B-25: **invariato** (`c55217c1…` = EXPECT[`agg`]).

Dipendenza implicita da contenuto CRLF di `run_once`: **nessuna** nel codice acquire (G2B-26 fallì solo perché bash non accettava `pipefail\r`).

---

## 5. Verifiche launcher LF

| # | Verifica | File/riga | Atteso | Effettivo | Natura | Esito |
|---|----------|-----------|--------|-----------|--------|-------|
| 1 | Percorso run_once → acquire | run_once L6–28 | SCRIPT=acquire | invariato | statica | **PASS** |
| 2 | Vecchio SHA come pin operativo | acquire EXPECT | assente | assente | — | **PASS** |
| 3 | Controlli SHA su run_once | acquire integrity | nessuno | nessuno | — | **PASS** |
| 4 | Nuovo SHA accettato dai pin | — | n/a (non pinato) | non confrontato | — | **PASS** |
| 5 | Nessuna dipendenza CRLF | acquire / run_once | logica LF-safe | LF su disco | statica | **PASS** |
| 6 | Pin altri componenti | §4 | match file | match | operativo | **PASS** |
| 7 | AGG + pin | EXPECT L42 | `c55217c1…` | `c55217c1…` | operativo | **PASS** |
| 8 | `bash -n` | run_once | RC 0 | **BASH_N_RC=0** | eseguito locale | **PASS** |
| 9 | Fail-closed auth | run_once L9–16 | exit 90/91 pre-remote | invariato (G2B-27: RC 91 senza EXECUTE) | statica + evidenza G2B-27 | **PASS** |

---

## 6. Discrepanze

| Voce | Bloccante? | Nota |
|------|------------|------|
| Report G2B-25 cita ancora SHA CRLF di run_once | no | documentale; file aggiornato a LF (G2B-27) |
| `ALLOWLIST_CMDS` collStats vs `$collStats` | no | documentale (G2B-22C/25) |
| Bootstrap può ancora riscrivere LF su run_once | operativo se usato | percorso consigliato resta `run_once` diretto, non bootstrap |

Nessuna incompatibilità **operativa** tra SHA launcher LF e pin G2B-22.

---

## 7. Operazioni remote

Railway CLI · tunnel · mongosh · MongoDB · acquisizione · deploy: **non eseguiti**.

---

## 8. Conclusione

Il nuovo SHA `9cd2abba…` di `_g2b22_run_once.sh` è coerente con il percorso: **non è un pin operativo** di `integrity()`; i pin reali (incluso G2B-21 launcher e AGG) combaciano coi file presenti; fail-closed e `bash -n` restano validi.

**READY_FOR_NEW_AUTH**

STOP.
