# REPORT — G2B-14 Production Read-Only Aggregated Acquisition

Data: 2026-12-04  
Autorizzazione: **OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-14 — UNA SOLA ACQUISIZIONE AGGREGATA MONGODB PRODUCTION READ-ONLY CON RUNNER V5.1.4**  
Verdetto step: **FAIL** (gate operativo Production non armato — acquisizione non eseguita)  
Retry: **nessuno**

---

## 1. Riferimento autorizzazione Founder

Formula ricevuta e riconosciuta:

```text
OMNIA — AUTORIZZAZIONE ESPLICITA — G2B-14 — UNA SOLA ACQUISIZIONE AGGREGATA MONGODB PRODUCTION READ-ONLY CON RUNNER V5.1.4
```

Perimetro autorizzato: una sola acquisizione aggregata RO su MongoDB Production / DB `omnia` tramite runner V5.1.4 già validato.  
Vincolo vincolante da G2B-14 FASE 2: attivare solo se il meccanismo è **già implementato e documentato** e **non richiede modifiche** al runner/helper validati. In caso contrario: **STOP**, non aggirare il gate.

---

## 2. Matrice precheck / evidenza / verdetto

| # | Controllo | Evidenza | Verdetto |
|---|-----------|----------|----------|
| 1 | Runner effettivo `/tmp/g2b_mongo_ro_run_v5_1_4.sh` | file regolare presente | **PASS** |
| 2 | SHA runner = G2B-13 | `a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd` | **PASS** |
| 3 | SHA agg V5.1.4 = G2B-13 | `02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f` | **PASS** |
| 4 | SHA scrub V5.1.4 = G2B-11/13 | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | **PASS** |
| 5 | SHA meta I/O V5.1.4 | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | **PASS** |
| 6 | SHA telemetry V5.1.4 | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | **PASS** |
| 7 | SHA probe JS V5.1.4 | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | **PASS** |
| 8 | SHA identity V4 | `f4150ab48d933bb1463e37c7386d979fb7d34a977bd5ad96a1f2a1cc3ad5ab0b` | **PASS** |
| 9 | SHA static check | `45d1585eb6f1e7fab0a9b1b747374067abc4affa245294a2434c476288b0b55a` | **PASS** |
| 10 | File regolari, no symlink | precheck `_g2b14_precheck.py` | **PASS** |
| 11 | Mode runner 0700; scrub/agg/helpers 0600 (identity 0777 legacy V4) | `ls -lL` | **PASS** (identity mode legacy accettato; non modificato) |
| 12 | Dipendenze operative V5.1.4 | default SCRUB/PROBE pinati V5.1.4 | **PASS** |
| 13 | Assenza dipendenze path V5.1.2/V5.1.3 | default path non puntano a v5_1_2/v5_1_3 | **PASS** |
| 14 | DB target documentato | agg `DB_NAME="omnia"` locked | **PASS** (documentale) |
| 15 | Operazioni agg read-only | static allowlist + forbid write/find | **PASS** (documentale) |
| 16 | **Gate operational armato** | vedi §2.1 | **FAIL** |

### 2.1 Gate operativo — dettaglio

Ispezione statica di `/tmp/g2b_mongo_ro_run_v5_1_4.sh`:

```bash
operational)
  die "OPERATIONAL_BLOCKED"
  ;;
```

- Nessun `railway connect` / `railway status` nel runner.
- Nessuna implementazione `run_operational` / `load(agg)` su canale Production.
- Meta package: `operational_armed=no` (G2B-13).
- Report G2B-13 §9–§11: connect Railway **non implementato**; condizioni future includono esplicitamente «Unlock/implementazione del path operational».

Verifica runtime del gate (non acquisizione):

```text
comando: G2B_MODE=operational bash /tmp/g2b_mongo_ro_run_v5_1_4.sh
stdout:  STOP:OPERATIONAL_BLOCKED
exit:    1
```

Conclusione FASE 2: l’autorizzazione G2B-14 **non** può essere esercitata sul binario validato senza **modificare** il runner per armare connect+load. G2B-14 vieta di aggirare il gate e vieta modifiche al runner in questo step → **STOP**.

---

## 3. Identificazione del target effettivo

| Campo | Valore autorizzato | Valore raggiunto in G2B-14 |
|-------|--------------------|---------------------------|
| Progetto | `omnia-api` | **non raggiunto** |
| Environment | `production` | **non raggiunto** |
| Servizio | MongoDB (non mkOx) | **non raggiunto** |
| Database | `omnia` | **non raggiunto** |

Motivo: nessuna connessione avviata. Target resta solo documentale (identity assert + agg lock), non verificato live.

---

## 4. Hash e versioni artefatti usati (precheck)

| Artefatto | SHA-256 | Esito vs G2B-13/V5.1.4 |
|-----------|---------|------------------------|
| `g2b_mongo_ro_run_v5_1_4.sh` | `a512078682267ee463272425398280fe7dc6a00f6c549b2e1b576e019cfdc8fd` | match |
| `g2b_mongo_ro_agg_v5_1_4.js` | `02e0680279ec12ae4cddd3abe66786811e05861c490dddc068f73874a5dccb8f` | match |
| `g2b_mongo_ro_scrub_v5_1_4.py` | `ebd61f36a43572a9ad37f3a660332b43301051537d901faee24d86f87da3dced` | match |
| `g2b_mongo_ro_meta_io_v5_1_4.py` | `dbb56219e21b41065539f90f2a7147c820a462122c9a4d08f12a04fed4d8b64f` | match |
| `g2b_mongo_ro_load_telemetry_v5_1_4.py` | `4ecc9d7d6dd3f0586dc48b61fa3e6f16b9882939ba3d82457bb14cee2af9485f` | match |
| `g2b_mongo_ro_stdin_probe_v5_1_4.js` | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | match |
| `g2b_mongo_ro_identity_assert_v4.py` | `f4150ab48d933bb1463e37c7386d979fb7d34a977bd5ad96a1f2a1cc3ad5ab0b` | match |
| `g2b_mongo_ro_agg_static_check_v5_1_4.py` | `45d1585eb6f1e7fab0a9b1b747374067abc4affa245294a2434c476288b0b55a` | match |

Helper V5.1.4 **non** reinstallati / **non** modificati in G2B-14.

---

## 5. Comando effettivamente eseguito e timestamp

| Voce | Valore |
|------|--------|
| Acquisizione aggregata Production | **NON ESEGUITA** |
| Unico comando runner invocato | `G2B_MODE=operational bash /tmp/g2b_mongo_ro_run_v5_1_4.sh` |
| Scopo | sola prova gate (FASE 2) |
| Esito | `STOP:OPERATIONAL_BLOCKED` · exit 1 |
| Secondo run / retry acquisizione | **nessuno** |

Timestamp UTC della prova gate: 2026-12-04 (sessione G2B-14; esecuzione immediata post-precheck).

Comando acquisizione **non** lanciato (sarebbe stato, se armato):

```bash
G2B_MODE=operational \
G2B_MONGO_OPERATIONAL_AUTH='…' \
G2B_STATUS_FIXTURE=/path/to/railway_status_production.json \
bash /tmp/g2b_mongo_ro_run_v5_1_4.sh
```

Anche con auth env, il binario attuale termina comunque con `OPERATIONAL_BLOCKED` prima di qualsiasi connect.

---

## 6. Exit code e gate V5.1.4

| Voce | Stato |
|------|--------|
| Exit prova gate | 1 |
| `STOP:OPERATIONAL_BLOCKED` | sì |
| Gate marker scrub / `G2B_STDIN_PROBE_OK` su acquisizione | **non applicabile** (acquisizione assente) |
| `acquisitionComplete` | **non disponibile** |
| Criterio «exit 0 + completezza + marker + scrub» | **non soddisfatto** |

---

## 7. Risultati aggregati per collection

| Categoria | Stato |
|-----------|--------|
| Nomi collection Production | **dato non disponibile** |
| Conteggi / collStats | **dato non disponibile** |
| Indici | **dato non disponibile** |
| dbStats | **dato non disponibile** |

Nessun valore sostituito con zero. Nessuna completezza dichiarata.

---

## 8. Statistiche indici e metadati

**Non disponibili** — nessuna acquisizione eseguita.

---

## 9. Completezza e limiti

| Voce | Stato |
|------|--------|
| Acquisizione completa rispetto al perimetro G2B-13 | **no** |
| Motivo blocco | path `operational` non implementato / non armato sul runner validato |
| Limitazione | richiede step autorizzato di **armamento** (modifica runner o wrapper documentato) **prima** di una nuova acquisizione |

### Requisito preciso per sbloccare (senza aggiramento)

Serve una **nuova autorizzazione esplicita Founder** che consenta, in uno step dedicato (non G2B-14 acquisizione):

1. Implementare/armare nel runner V5.1.4 (o successore hash-pinnato) il path `operational` con:
   - assert identity Production (`omnia-api` / `production` / service `MongoDB` id atteso, non mkOx);
   - canale RO documentato (es. `railway connect MongoDB` o equivalente già collaudato) **senza** eco URI/secret;
   - una sola `load(/tmp/g2b_mongo_ro_agg_v5_1_4.js)` via mongosh sul DB `omnia`;
   - scrub V5.1.4 + fail-closed su marker/completezza;
   - nessun document read / dump / write.
2. Conservare pin hash post-armamento e rieseguire precheck.
3. Solo dopo armamento validato: **nuova** auth di acquisizione singola (tipo G2B-14) sull’artefatto armato.

G2B-14 da sola **non** autorizza quel lavoro di implementazione.

---

## 10. Confronto con baseline documentate

| Baseline | Confronto G2B-14 |
|----------|------------------|
| Auth A `dataSize` / 57 coll. | **non confrontabile** (nessun dato acquisito) |
| DEC-2 / AUTH-NAMES-57 | **non confrontabile** |
| Mapping DOMAIN_FOCUS G2B-13 | solo documentale; **non verificato live** |
| Probe V5.1.4 PASS | invariata; non rieseguita |

---

## 11. Conferma operazioni vietate non eseguite

| Divieto | Conferma |
|---------|----------|
| Lettura/export documenti | **non eseguita** |
| Dump / backup / restore / export | **non eseguita** |
| Insert/update/replace/delete/drop | **non eseguita** |
| Create/modify indici | **non eseguita** |
| Modifiche Railway / Mongo / env persistenti | **non eseguite** |
| Accesso mkOx / staging | **non eseguito** |
| Retry / seconda acquisizione | **non eseguita** |
| Modifica/reinstall helper V5.1.4 | **non eseguita** |
| Modifica evidenze storiche | **non eseguita** |
| Toshiba | **non toccato** |
| Commit / push / merge / deploy | **non eseguiti** |
| Aggiramento gate / patch runner | **non eseguiti** |

---

## 12. Criteri di accettazione G2B-14

| Criterio | Esito |
|----------|-------|
| Target Production verificato | **FAIL** (non raggiunto) |
| Runner V5.1.4 integro | **PASS** |
| Una sola acquisizione | **N/A** — zero acquisizioni (corretto rispetto al blocco gate) |
| Gate completo superato | **FAIL** |
| Risultati aggregati coerenti/completi | **FAIL** (assenti) |
| Output sicuro/scrubbed di acquisizione | **N/A** |
| Nessuna operazione fuori auth | **PASS** |

### Verdetto complessivo

**FAIL**

Motivo unico materiale: gate `OPERATIONAL_BLOCKED` — il consenso Founder G2B-14 non può essere esercitato sul runner validato senza modifiche di armamento non autorizzate in questo step. Acquisizione **non** eseguita. Nessun aggiramento.

---

## 13. SHA-256 di questo report

SHA-256 del contenuto report **esclusa** la riga hash di §13 (LF): `4946eb371c192e0f6b4f895c57b8eda76a9719fc8b208db014eb1e416c027be6`

## 14. STOP FINALE

- Nessun retry.
- Nessuna correzione automatica del runner.
- Nessuna ulteriore acquisizione.
- Nessun restore/backup/verifica aggiuntiva.
- G2-B **non** dichiarato chiuso.

STOP — attendere nuova decisione Founder (armamento operational + successiva acquisizione).
