# REPORT — G2B-40 Local Readiness (acquisizione RO futura)

Data: 2026-12-05  
Mandato: verifica **locale/offline** · **nessuna** modifica · **nessuna** esecuzione runner/launcher · **nessuna** Production/Railway/mongosh  
Domanda: la catena G2B locale è tecnicamente pronta per *valutare* una futura singola acquisizione RO Production?

## Verdetto finale

**LOCAL_READY_FOR_FOUNDER_REVIEW**

Il pacchetto locale ispezionato è coerente, fail-closed sui gate noti, con telemetria/classificazione post-G2B-39 e IPv6 `::` non più assunto dual-stack.  
**Non** si dichiara che Production sia pronta, né che il tunnel/forwarding Railway funzioni: G2B-37 resta l’ultimo contatto Production (ECONNREFUSED), non rieseguito.

Nessun difetto **locale bloccante** che richieda una correzione di codice prima della review Founder.  
Il rischio residuo decisivo (LISTEN ≠ forwarding Mongo) **richiede** una verifica remota **solo** con nuova autorizzazione Founder.

---

## 1. Sintesi esecutiva

| Area | Stato G2B-40 |
|------|----------------|
| Pin acquire ↔ run_once | coerenti (misurati) |
| AGG RO | invariato, limiti RO presenti nel sorgente |
| Gate identity / mkOx | presenti nel codice (statico) |
| Gate AF / `::` fail-closed | presenti (statico + report IPv6) |
| Recheck pre-mongosh | presente immediatamente prima di `subprocess.run(mongosh)` |
| No probe TCP connect+close | `create_connection` assente; `tcp_ok` solo def vietata |
| Suite offline | dichiarata 18/18 nei report/artefatto; **non** rieseguita in G2B-40 |
| Connettività Production | **non dimostrata** (ultimo FAIL G2B-37) |

---

## 2. File e report esaminati

### Report (lettura)

| Report | SHA-256 misurato ora |
|--------|----------------------|
| G2B-37 Production RO | `f23185a9063335962ca86cc9ffbed26530a1866f0cb85c4589c6fce9a8e04cde` |
| G2B-38 E2E plan | `4eb8ae35a5493eb3955fb48250fba34e37e255734a96111cbcc0979ddbc51259` |
| G2B-39 remediation | `f7e681ed29494f8a8e33570436e5e3423156c433475997ee47951e91d08d82b9` |
| G2B-39 IPv6 fail-closed | `cd44f7a295a8931f3271a811ffbe5afc75a19a64adc7d5dc28080a09b5f4d6f0` |
| G2B-39R pin regularization | `7a57e4c56576216572467daa162d2164fd56c843de73f685f5df4a86eb39bc5a` |

### Componenti tecnici (SHA misurati ora via `sha256sum`, senza script)

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `d861d62c2dfda178fac6b23ff4d12ff1beb952b2acba21616c3d86ab38c8cb0e` |
| `_g2b22_run_once.sh` | `35da8f2f2fc9f9bb60b837c4d5c13fec09d8a54ec9d08eda50481a6b46f9c5fe` |
| `_g2b22_agg_ro.js` | `c55217c18f88399a25f3ee3a3b2b697a44f418c7bf9b005c48c77ed42449769e` |
| `_g2b38_e2e_offline_suite.py` | `0087f0da764c39f9812d0c9506cd503d3e220ac0f24fcb0f3673b641caf622ed` |
| `_g2b38_fake_tunnel_helpers.py` | `41cc36e052d5606d2b788ccf66dfcf06e23941c1f25d842f91629f515626b557` |

Artefatto suite (dichiarato, non rieseguito): `g2b39_e2e_result.json` presente in staging.

---

## 3. Cosa è dimostrato localmente (ispezione G2B-40)

| Voce | Evidenza ispezionata |
|------|----------------------|
| Pin `EXPECTED_ACQUIRE_SHA` = SHA acquire | L12 run_once = `d861d62c…` = `sha256sum` acquire |
| AGG SHA file = EXPECT storico | file `c55217c1…` |
| Nessun `create_connection` in acquire | `grep` → `NO_CREATE_CONNECTION` |
| `tcp_ok` non chiamato nel percorso | sola `def tcp_ok` (raise vietato); busy/leftover via `ss` |
| Gate1 + recheck prima di mongosh | L1231 gate; L1261–1290 recheck; L1302 mongosh |
| Classificazione errori | `classify_mongosh_failure` L247+; uso L1320–1324 prima del parse su network fail |
| AF `::` non compatibile per assunzione | L224–229 `ipv4_loopback_compatible=None`, reason `ipv6_wildcard_dualstack_unproven` |
| Identity MongoDB pin + mkOx non selezionato | `MONGO_ID` L59; `mkox_selected: False` L867 |
| Zero retry / attempts=1 | `tunnel_meta` L1126; persist fail/success |
| Cleanup | `kill_owned_tree` + `finally` |
| AGG RO | `DB_NAME=omnia`, `EXACT_COUNT=false` locked; commenti no find/mutations |
| Auth string launcher | ancora etichetta tecnica G2B-22 (invariata, come da P11) |

---

## 4. Cosa è soltanto dichiarato dai report precedenti (non rieseguito qui)

| Voce | Fonte | Nota G2B-40 |
|------|-------|-------------|
| Suite offline 18/18 PASS (T01–T17 + T05W) | G2B-39 / IPv6 impl + `g2b39_e2e_result.json` | **non** rieseguita (divieto di ripetere test non indispensabili / no script suite) |
| G2B-39 remediation completa P1–P10a | REPORT-G2B-39 | accettata come dichiarazione; codice ispezionato conferma presenza meccanismi |
| G2B-39R scostamento pin regularizzato | REPORT-G2B-39R | pin ancora coerente (rimisurato) |
| Tunnel G2B-21 verificato | contesto | non riesaminato operativamente; non prova Mongo E2E |
| G2B-37 ECONNREFUSED dopo gate PASS | REPORT-G2B-37 | **ultimo** esito Production noto |

---

## 5. Cosa richiede necessariamente verifica remota autorizzata

| Proprietà | Perché non locale |
|-----------|-------------------|
| Forwarding Railway → Mongo Production utilizzabile da mongosh | G2B-37: LISTEN/owner OK, poi ECONNREFUSED; G2B-38: LISTEN ≠ connectivity |
| Comportamento live `railway connect --tunnel-only` | CLI/rete proprietaria |
| Persistenza tunnel sotto sessione acquisizione | solo live |
| Esito reale AGG su db `omnia` Production | richiede mongosh+Mongo autorizzati |

Mitigazione già nel codice locale (da ispezione): telemetria post-fail, taxonomy `MONGOSH_ECONNREFUSED`, recheck, AF fail-closed — utili **al prossimo** tentativo autorizzato, non sostitutivi di esso.

---

## 6. Matrice dei gate (statica)

| Gate | Dove | Fail-closed | Probe TCP |
|------|------|-------------|-----------|
| Auth env / LIVE_AUTH | `require_auth` + run_once | sì | no |
| Integrity EXPECT (+ run_once stable) | `integrity` | sì | no |
| RO policy / AGG | `static_ro_gates` | sì | no |
| Porta libera | `port_listening` (ss) | sì | no |
| Railway identity + MongoDB id + !mkOx | `verify_railway_identity` | sì | no |
| Creds → URI `127.0.0.1` | `build_local_uri_from_vars` | sì | no |
| Ready LISTEN | loop `port_listening` | sì | no (LISTEN ≠ usable) |
| Gate1 owner+AF | `pre_mongosh_tunnel_gate` | sì | no |
| Gate2 recheck | stesso, subito prima mongosh | sì | no |
| DB name in sessione | eval mongosh | sì | n/a (post-connect) |
| Cleanup process group | `kill_owned_tree` / finally | sì | leftover solo ss |

---

## 7. Difetti bloccanti locali?

| Difetto candidato | Blocca LOCAL_READY? | Azione |
|-------------------|---------------------|--------|
| ECONNREFUSED Production (G2B-37) | **No** come bug di codice locale non corretto; **Sì** come prova E2E mancante | Solo futura auth Founder Production |
| LISTEN ≠ forwarding | strutturale noto | telemetria già in loco; non “fixabile” offline |
| `tcp_ok` ancora definito | no (vietato/raise) | nessuna correzione minima necessaria ora |
| Helper residuo `_g2b39r_verify_pin.py` (se presente) | no funzionale | cleanup cosmetico fuori scope G2B-40 |
| Suite non rieseguita in G2B-40 | no (dichiarazione precedente + codice allineato) | Founder può chiedere rerun dedicato se vuole |

**Nessuna correzione locale minima proposta da implementare ora.**

---

## 8. Distinzione richiesta dai criteri

1. **Dimostrato localmente (G2B-40):** pin, assenza `create_connection`, presenza recheck/taxonomy/AF/`::` unproven, identity/mkOx flags, AGG RO locks, SHA file.
2. **Dichiarato da report precedenti:** 18/18 suite, chiusura G2B-39/IPv6/39R, storia G2B-21/37.
3. **Solo remoto autorizzato:** usabilità reale tunnel→Mongo Production.
4. **Blocchi residui:** nessuno di codice locale bloccante; blocco **epistemico** = E2E Production non verificata.
5. **Singolo passo successivo consigliato:** review Founder di questo report; se positivo, formulare **una** nuova autorizzazione Founder per **un solo** tentativo RO Production sul pacchetto pin-ato attuale (SHA sopra), senza altre remediation preventive cieche.

---

## 9. Attività successiva (solo se Founder decide)

Non eseguita qui. Eventuale formulazione futura (non un comando da lanciare ora):

- Autorizzazione esplicita Founder one-shot RO Production.
- Ingresso: `_g2b22_run_once.sh` con pin `EXPECTED_ACQUIRE_SHA=d861d62c…`.
- Stop al primo errore; report dedicato; auth consumata.

---

## 10. Sicurezza G2B-40

Confermato per questo step:

- nessun Railway / tunnel / mongosh / Mongo / deploy;
- nessun runner/launcher eseguito;
- nessun file di prodotto modificato (solo creazione di questo report).

**STOP.** Attendere valutazione Founder.
