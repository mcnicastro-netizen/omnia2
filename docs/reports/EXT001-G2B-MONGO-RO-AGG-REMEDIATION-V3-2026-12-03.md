# EXT-001 G2-B-MONGO-RO-AGG — Remediation V3 (locale)

**Data:** 2026-12-03 Europe/Rome  
**Auth:** `OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE` (solo remediation locale di questo mandato)  
**Verdetto tecnico locale:** **PASS CON LIMITAZIONI**  
**Production MongoDB:** **NON interrogato** · gate operational **chiuso** · auth operativa **NON firmata**

---

## 1. Obiettivo e perimetro

Completare in un unico ciclo la remediation locale di runner/helper/scrub/agg/test (V3), preservando V2, con zero accessi remoti.

Consentito: creazione V3, fixture, test locali, report.  
Vietato: Railway, tunnel, mongosh su DB reale, Toshiba, commit/push, overwrite V2.

---

## 2. Inventario V2 (invariato)

| File | SHA-256 (before=after) |
|------|------------------------|
| `/tmp/g2b_mongo_ro_run_v2.sh` | `3e3cb9f4fdfbbcfeb01a796eafbf7ea6d0d301b54b51d65fc4400d6442cdc553` |
| `/tmp/g2b_mongo_ro_identity_assert.py` | `2e3f0a7878c0d99f3e6a7bb1d7ac15d7e3904719441a6ac327e7e2596820a1ef` |
| `/tmp/g2b_mongo_ro_scrub.py` | `dec30773ad26eccaf382a5755665cd20e1375be6b6f1b50a3290b24f505b6f1d` |
| `/tmp/g2b_mongo_ro_local_tests.sh` | `b33196d32ab4f01a1fe6b8887d2859eee8a6e329fe38189919634f443e437eec` |
| `/tmp/g2b_mongo_ro_agg.js` | `8199211b1f056e632e91368e939885613ed142c416a325bb4783052dde30f995` |

`diff` before/after: **identici** (`V2_UNCHANGED`).

---

## 3. Difetti V2 affrontati

1. `log()` stampava raw su stdout.  
2. Identity senza Service ID / Environment ID rigorosi; `mkOxSelected` hardcoded.  
3. Suite V2 senza transcript completo su disco.  
4. Aggregatore con `countDocuments` su tutte le collection.  
5. Nessun protocollo documentato tunnel↔server (solo design futuro).

---

## 4. Modifiche V3 (nuovi path)

| Artefatto | SHA-256 |
|-----------|---------|
| `/tmp/g2b_mongo_ro_run_v3.sh` | `e8c1792b6b11975a00596e153a5fca42cafc58eedc6189ab95b7803a2b2fd6f9` |
| `/tmp/g2b_mongo_ro_identity_assert_v3.py` | `a1225809c84797f64ce7f45222b86f83a3a74929abaf9b6f0da0a0d5d440198e` |
| `/tmp/g2b_mongo_ro_scrub_v3.py` | `6d0fbebbaebc48ad4d1d65ea067739c1a895e79a4596398c836243a8c31aeb0d` |
| `/tmp/g2b_mongo_ro_agg_v3.js` | `87c966e81fd896525c76f6986bfad5a04bba9bd8174d1ff3b505ad7033b33865` |
| `/tmp/g2b_mongo_ro_local_tests_v3.sh` | `27746d762c155a0bd1e513134693c56433ff9c13ce9e1a62b65f5ecbe4407494` |
| `/tmp/g2b_mongo_ro_agg_static_check_v3.py` | `ddc0fb461c22a32f8987cfab7477ada49fc842e163aa80e82a6419542939935c` |
| `/tmp/g2b_mongo_ro_stdin_probe_v3.js` | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` |

Output isolato: `/tmp/g2b-mongo-v3/` (0700). Fixture: `/tmp/g2b-mongo-fixtures-v3/`.

### Nota Service ID

Nella tabella del mandato Founder compariva Service ID `b68b446c-…`: negli artefatti storici è il service **`omnia-api` (API)**, non MongoDB.  
V3 usa Service ID MongoDB verificato da `status.json` / evidenze G2-B: **`687fe570-6b09-40e5-957e-7fac91f5c93e`**.  
Environment ID storico disponibile: **`4d1606dc-6676-4b09-b088-7fececcd475b`** (non UNKNOWN).

---

## 5. Architettura V3

- **Logging allowlist** + scrubber secondario; scrub failure → STOP; nessun raw su stdout/stderr del runner.  
- **Identity fail-closed**: project id/name, env name+id, exactly one MongoDB, service id match, exclude mkOx, reject ambiguous/malformed.  
- **Agg allowlist-only**, sequential, `maxTimeMS` budget, exact count **off** by default (`collStats` estimate).  
- **Operational**: sempre `STOP:OPERATIONAL_BLOCKED` (nessun railway/connect).  
- **Tunnel protocol**: solo documentato (sezione 12), non implementato.

---

## 6–7. Suite e transcript

- Transcript: `/tmp/g2b-mongo-v3/suite_transcript.txt`  
- Results TSV: `/tmp/g2b-mongo-v3/suite_results.tsv`  
- Summary: **pass=29 fail=0** (`suite_summary.txt`)  
- Timestamp locale: 2026-12-03T10:44:18+01:00 → 10:44:25+01:00  

Ogni riga TSV = test eseguito con evidenza (exit + artefatti).

---

## 8. Matrice test (sintesi)

29/29 PASS — dettaglio inline nella risposta Founder e in `suite_results.tsv`.

---

## 9. Verifiche read-only / blocco operativo

- Nessun comando `railway` nel runner V3 eseguibile.  
- `mongosh` solo `--nodb` in probe locale.  
- `G2B_MODE=operational` (± token ± fixture) → STOP.  
- V2 hash stabili.

---

## 10. Analisi carico (proposta, non certificata Production)

| Parametro | Valore proposto |
|-----------|-----------------|
| Collection | solo ALLOWLIST (29 nomi) |
| Exact count | default **off** |
| `maxTimeMS` | 5000 per count se abilitato |
| Esecuzione | sequenziale |
| Su timeout/errore | STOP / mark error (no retry loop) |

Non dichiarato “safe for Production” senza auth/evidenze live.

---

## 11. Protocollo futuro identità tunnel (documentale only)

Fail-closed, **non implementato** in V3:

1. Identity Railway (project/env/service id) PASS.  
2. Associazione non ambigua service→tunnel (attestazione CLI/UI da definire).  
3. Verifica server Mongo raggiunto (`hello`/`buildInfo`/topology) vs atteso.  
4. Verifica DB name `omnia`.  
5. Solo allora aggregati.  
STOP se qualsiasi anello manca.  
**Identity JSON ≠ prova del peer tunnel.**

---

## 12. Problemi risolti / residui

**Risolti (locale):** logging allowlist+scrub channels; identity rigorosa; agg minimizzato; suite con transcript; operational locked; V2 preservata.

**Residui / non dimostrabili:**

- Nessuna prova live del peer tunnel/DB.  
- Scrubber deny-list non copertura universale secret.  
- Budget carico non validato su Production.  
- Compatibilità `railway connect` stdin non dimostrata (solo mongosh --nodb).  
- Auth operativa Founder assente.

---

## 13. Operazioni non effettuate

Railway · tunnel · Mongo dati · Toshiba · dump/restore · commit/push · overwrite V2 · sblocco operational.

---

## 14. Decisione tecnica

**PASS CON LIMITAZIONI** — V3 locale verificata e pronta per **decisione Founder** sull’autorizzazione operativa separata.  
**Non** Production Ready. HOLD invariato.
