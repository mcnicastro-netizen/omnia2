# REPORT — G2-B PRE-FLIGHT `probe_debug.sh` (V4)

Data locale: 2026-12-03  
Installazione LF: chiusa PASS (12/12)  
Questa attività: **sola lettura** — probe e helper **non eseguiti**

---

## 1. Verdetto complessivo

### **READY FOR FOUNDER AUTHORIZATION**

Nessun P0/P1 di sicurezza aperto sul codice del probe e sulle dipendenze dirette.  
Hash baseline **tutti MATCH**. Grafo dipendenze ricostruito senza elementi critici ignoti.

**Condizione operativa obbligatoria (non sicurezza del codice, ma successo della run):**  
Al momento della review, `/tmp/g2b-mongo-v4` **esiste già** ed è popolato da artefatti di suite precedenti.  
`meta_io init-dir` è fail-closed (`META_DIR_EXISTS`). Una esecuzione del solo probe **senza** rimozione preventiva di quella directory terminerà con STOP sicuro, non con PASS.

La richiesta Founder (§9) include quindi, in ordine:

1. verifica assenza (o cleanup autorizzato) di `/tmp/g2b-mongo-v4`;  
2. **una** esecuzione di `/tmp/probe_debug.sh`.

Questo **non** autorizza l’esecuzione. Serve firma Founder sul testo §9.

---

## 2. Hash effettivi vs baseline

| File | SHA-256 effettivo | Baseline | Esito |
|------|-------------------|----------|-------|
| `/tmp/probe_debug.sh` | `16ecbb13e4dc149d4f70d80979acbafd415a6cce5ad2ff2ddb85ed952e782de6` | uguale | **MATCH** |
| `/tmp/g2b_mongo_ro_scrub_v4.py` | `b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f` | uguale | **MATCH** |
| `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | `2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d` | uguale | **MATCH** |
| `/tmp/g2b_mongo_ro_meta_io_v4.py` | `b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83` | uguale | **MATCH** |
| `/tmp/debug_v4.py` | `807410c2c76b4342362d0fec4b730c690c4ade24cdd32075357ea101b8fcd7b2` | uguale | **MATCH** |

---

## 3. Grafo delle dipendenze

```
probe_debug.sh
├── esterni PATH: python3, mongosh, mktemp, grep, wc, tr, rm, printf
├── /tmp/g2b_mongo_ro_meta_io_v4.py          [invocato; poi sostituito da staged]
│     └── stdlib only (os, errno, stat, sys) — no rete
├── /tmp/g2b_mongo_ro_stdin_probe_v4.js      [stage-dep → OUT_DIR/stdin_probe_staged.js]
├── /tmp/g2b_mongo_ro_scrub_v4.py            [stage-dep → OUT_DIR/scrub_staged.py]
└── creati a runtime:
      /tmp/g2b-mongo-v4/                     [init-dir esclusivo]
      /tmp/g2b-mongo-v4/probe_debug_meta.txt [init-meta / append via meta_io]
      /tmp/g2b-mongo-v4/stdin_probe_staged.js
      /tmp/g2b-mongo-v4/scrub_staged.py
      /tmp/g2b-mongo-v4/meta_io_staged.py
      mktemp: stdout/stderr/scrub temps      [cleanup trap EXIT]
```

**Non nel grafo di esecuzione del probe** (installati da `install_lf`, ma **non** referenziati da `probe_debug.sh`):

- `/tmp/debug_v4.py` — **pericoloso se eseguito** (lancia runner/suite via subprocess). Il probe **non** lo chiama.
- runner / suite / agg / fixtures — assenti dal testo del probe (verificato: no `run_v4`, `agg_v4`, `debug_v4`, `railway`, `mongodb://`).

File aggiuntivi letti per la review (motivati):

| File | Motivo |
|------|--------|
| `/tmp/g2b_mongo_ro_meta_io_v4.py` | dipendenza diretta invocata |
| `/tmp/g2b_mongo_ro_scrub_v4.py` | dipendenza diretta invocata |
| `/tmp/g2b_mongo_ro_stdin_probe_v4.js` | payload mongosh |
| `/tmp/debug_v4.py` | baseline hash; conferma **non** raggiungibile dal probe |
| elenco `/tmp/g2b-mongo-v4/` | precondizione OUT_DIR |

---

## 4. Matrice operazione / percorso / effetto / controllo / rischio

| Operazione | Percorso | Effetto | Controllo | Rischio residuo |
|------------|----------|---------|-----------|-----------------|
| `meta_io init-dir` | `/tmp/g2b-mongo-v4` | mkdir 0700 esclusivo | path fisso; STOP se esiste/symlink | Ambiente sporco → STOP (oggi: dir presente) |
| `meta_io init-meta` | `.../probe_debug_meta.txt` | create O_EXCL\|NOFOLLOW 0600 | path fisso | — |
| `meta_io stage-dep` ×3 | src `/tmp/*_v4.*` → staged under OUT_DIR | copy esclusiva | O_NOFOLLOW, identity, EXCL dst | — |
| switch `META_IO` | `.../meta_io_staged.py` | append usano copia staged | assegnazione fissa post-stage | — |
| `meta_io append` | solo `probe_debug_meta.txt` | linee controllate (rc, version, verdict) | no newline in line; no dump mongosh | — |
| `mongosh --version` | — | check locale | solo exit; meta `mongosh_version=*` | binario non hashed |
| `mongosh --nodb --quiet --file "$PROBE_JS"` | staged JS | esegue marker print | `--nodb`; no URI nello script; output solo a mktemp | comportamento live mongosh non dimostrato staticamente |
| `printf load(...) \| mongosh --nodb` | staged path in load() | seconda invocazione | path fisso staged | idem |
| `sanitize_file` / scrub | mktemp → scrubbed | redazione | `G2B_SCRUB_MODE=sanitize`; deny-list; allowlist marker | scrub = prudence, non garanzia universale |
| `emit` | stdout | allowlist messaggi | `LOG_ALLOWLIST_REJECT` | — |
| `marker_present` | scrubbed out | grep marker | solo file scrubbed | — |
| `cleanup` trap | mktemp files | rm temps | non rimuove OUT_DIR/meta (intenzionale) | artefatti restano in OUT_DIR |
| — | — | — | **non** scrive DB/app/repo/.env | — |

---

## 5. Matrice controlli

| Controllo | Esito | Evidenza |
|-----------|-------|----------|
| Hash probe + dipendenze dirette | **PASS** | tutti MATCH |
| No railway/URI/mongodb nello script | **PASS** | scan testo |
| No invocazione runner/suite/debug_v4 | **PASS** | assenti dal probe |
| Scritture meta solo via meta_io | **PASS** | no `>>OUT_META` / truncate meta |
| Staged paths per mongosh/scrub | **PASS** | `--file "$PROBE_JS"`; no `*_SRC` in --file |
| `--nodb` su entrambe le invocazioni | **PASS** | due occorrenze operative |
| JS solo marker | **PASS** | `print("G2B_STDIN_PROBE_OK");` |
| meta_io fail-closed flags | **PASS** | require_flags STOP |
| Raw stdout/stderr non stampati | **PASS** | solo scrub + emit allowlist |
| Scrub universale anti-leak | **INFO** | sanitize redige; non reject_unknown |
| Mongosh non apre DB/remoto | **UNVERIFIED** (runtime) | flag `--nodb` + no URI; prova live non fatta |
| Integrità binario mongosh/python3 | **INFO** | PATH esterni non hashed |
| OUT_DIR assente pre-run | **FAIL ambiente** | dir esiste con artefatti suite → init-dir STOP |

Classificazione ambiente sporco: **P2/precondizione operativa** (fail-closed corretto; non è un difetto che apre accesso remoto). Blocca il *successo* della run, non la *sicurezza* del codice.

---

## 6. Problemi P0 / P1 / P2

| Sev | ID | Descrizione | Impatto |
|-----|-----|-------------|---------|
| — | — | **Nessun P0** | — |
| — | — | **Nessun P1 di sicurezza sul codice** | — |
| P2 | ENV-OUTDIR | `/tmp/g2b-mongo-v4` già presente | Probe → `STOP:META_DIR_EXISTS` finché non rimossa |
| P2 | SCRUB-PRUDENCE | mode `sanitize` redige, non rifiuta stream sconosciuti con exit 11 | Leak teorici se emit/meta fossero allargati; oggi meta/emit confinati |
| P2 | MONGOSH-BIN | mongosh da PATH non hashed | Trust ambiente locale |
| INFO | DEBUG-V4 | `debug_v4.py` installato ma fuori grafo | **Non** includere in auth probe; non eseguire |
| INFO | RUNTIME-NODB | prova runtime assenza connessione | Solo dopo auth ed esecuzione |

---

## 7. Limiti statici e runtime

**Staticamente dimostrato:** confinamento path; no URI/runner nel probe; meta via helper esclusivo; staging O_NOFOLLOW/EXCL; output allowlist; JS innocuo.

**Solo runtime:** semantica effettiva `mongosh --nodb`; assenza totale di traffico di rete; completezza dello scrub su output imprevisti del binario mongosh.

---

## 8. Conclusione motivata

Il probe è **circoscritto e fail-closed** per una singola diagnosi locale `mongosh --nodb` su JS marker staged, con metadati e dipendenze gestiti da `meta_io`, senza percorsi statici a DB/Railway/suite.

Idoneo a ricevere autorizzazione Founder **condizionata** a:

1. hash ancora MATCH immediatamente prima della run;  
2. `/tmp/g2b-mongo-v4` assente (cleanup dedicato se necessario);  
3. divieto assoluto di eseguire `debug_v4.py`, runner, suite, Mongo remoto.

---

## 9. Richiesta di autorizzazione Founder (pronta — non attiva)

```text
OMNIA — AUTORIZZAZIONE ESPLICITA — PROBE_DEBUG V4 (singola esecuzione locale)

PRECONDIZIONE A — Integrità (obbligatoria immediatamente prima)
  wsl sha256sum /tmp/probe_debug.sh
  atteso: 16ecbb13e4dc149d4f70d80979acbafd415a6cce5ad2ff2ddb85ed952e782de6
  wsl sha256sum /tmp/g2b_mongo_ro_meta_io_v4.py /tmp/g2b_mongo_ro_scrub_v4.py /tmp/g2b_mongo_ro_stdin_probe_v4.js
  attesi:
    meta_io  b702c05f2cd6842cf0b114faba32a6e9352dcce1ce1365d9b03fbc080e112e83
    scrub    b340a1f9c97a6dbda9b5d69897c63ee5ac7a39e7088da00b43ff51bd1819fd7f
    js       2fc7023dbacda6736f820a9e7ee74f4819ce5c535457438c992f56e82cfec13d
  Se qualsiasi hash differisce → STOP. Nessuna esecuzione.

PRECONDIZIONE B — Workspace probe (obbligatoria)
  /tmp/g2b-mongo-v4 NON deve esistere.
  Se esiste: QUESTA auth NON autorizza ancora il probe.
  Serve auth Founder SEPARATA di cleanup, limitata a:
    rimozione SOLO di /tmp/g2b-mongo-v4 (directory e contenuto)
  Vietato: rimuovere altri path /tmp; toccare .tmp-v4-build; eseguire debug_v4/runner.

COMANDO AUTORIZZATO (solo dopo A+B soddisfatte) — UNA volta:
  wsl bash /tmp/probe_debug.sh

Effetti ammessi:
  - creare /tmp/g2b-mongo-v4 (0700) e file staged/meta sotto di essa
  - mktemp temporanei (rimossi dal trap)
  - due invocazioni: mongosh --nodb --quiet --file staged JS; load(staged) via stdin
  - scrub sanitize su stdout/stderr catturati (non stampare raw)
  - stdout allowlist: PROBE_DEBUG_START|PROBE_FILE_OK|PROBE_LOAD_OK|PROBE_DEBUG_PASS|FAIL:*|STOP:*
  - append meta controllati (rc, version, verdict)

Effetti vietati (restano NON autorizzati):
  - debug_v4.py, run_v4, suite, agg, mongosh senza --nodb, URI Mongo, Railway, tunnel, .env
  - Git, Toshiba/VeraCrypt, Production
  - seconda esecuzione “per forzare” dopo STOP senza nuova auth
  - lettura/stampa di probe_debug_meta.txt oltre quanto necessario al post-check Founder

STOP immediato se:
  - STOP:* / FAIL:* / exit ≠ 0
  - hash pre-run mismatch
  - compare rete/DB non previsti (osservazione operatore)

POST-CHECK (exit 0 atteso):
  - linee: PROBE_DEBUG_START, PROBE_FILE_OK, PROBE_LOAD_OK, PROBE_DEBUG_PASS
  - file /tmp/g2b-mongo-v4/probe_debug_meta.txt contiene verdict=PASS
  - reportare output integrale; non procedere a runner/suite

Firma: precondizioni A+B + UNA esecuzione del comando sopra. Nient’altro.
```

---

## Dichiarazioni di chiusura

- Nessuna esecuzione di probe/helper/mongosh/runner  
- Nessuna modifica a helper oltre la creazione di questo report  
- Nessun accesso Railway/Mongo/.env/Git  

### READY FOR FOUNDER AUTHORIZATION
