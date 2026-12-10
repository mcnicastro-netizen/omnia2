# 📚 HAL Knowledge — Import & Cold Start (v0.64-w4-b14-2026-11-21)

**Ultimo aggiornamento**: 21-Nov-2026 sera (D-192 · W4/B14 · PR #242)  
**Corpus**: YAML in `memory/manuale/hal/*.yaml` (Cap. 1–27 + `00-api-codice`) · MD esclusi dal RAG ingest  
**Motore**: `hal_knowledge.py` · reindex: `POST /api/app/hal/knowledge/reindex?force=true` (super_admin)  
**Regola Founder D-084**: ogni ship aggiorna MD+YAML nello stesso giro — vedi `memory/MANUAL_SYNC.md`.  
**Nuove voci 21-Nov sera**: `api.b14-session-sot`.  
**Aggiornate 21-Nov sera**: `api.auth-lifecycle` (B14 revoke immediato, invite `get_raw`).  
**Nuove voci 21-Nov (S1)**: `immobili.lista-date-mancanti` · `api-keys.gate-attivazione-agenzia` · `api.s1-a007-a006`.  
**Aggiornate 21-Nov (S1)**: `immobili.lista-tabella-filtri-smart` · `api-keys.errori-comuni` · `api.properties` · `api.v1-gateway` · `api.d175-pr240` (MERGED).  
**Voci 20-Nov**: `mls.collaborazioni-workspace` · `mls.deal-chat`.  
**Voci 19-Nov**: `api.d175-c4-chiuso`.  
**Voci 18-Nov**: `api.master-ab-chiuso` · `api.dogfood-step1` · `api.mc042-r01-refresh`.

---

## 🎯 Cosa fa questo documento

- Descrive **come indicizzare** le 56 voci HAL nel motore già esistente `hal_knowledge.py`.
- Definisce la **strategia di chunking** (chunk = 1 voce YAML atomica, non arbitrary split).
- Fornisce le **5 query test di controllo** per validare il retrieval prima del rilascio.
- Documenta i **limiti attuali** (v0.1 è un cold start: il vero rilascio è dopo Cap. 5+).

---

## 🧠 Come funziona il retrieval in OMNIA (contesto tecnico)

**Motore**: `/app/backend/apps/immoweb/hal_knowledge.py` (già live).

**Approccio (D-061)**:
- **Retrieval**: **TF-IDF + cosine similarity** — no chiamate LLM sull'embedding.
  - Corpus attuale piccolo (~56 voci + docs interni) → TF-IDF batte in latenza gli embeddings neurali senza degradare la qualità per domande italiane.
- **Generation**: Gemini 3 Flash Preview via Emergent LLM Key (streaming SSE).
- **Confidence gate**:
  - `< 0.08` → risposta "insufficient_context" (rifiuta di rispondere).
  - `>= 0.08 && < 0.20` → risposta "medium" (con caveat).
  - `>= 0.20` → risposta "high-confidence".
- **Idempotenza**: chunk indicizzato con MD5 del contenuto sorgente, re-ingest solo se cambiato.

**Collezioni Mongo**:
- `hal_knowledge_chunks`: chunk indicizzati
- `hal_knowledge_meta`: matrice TF-IDF + vocab
- `hal_knowledge_sessions`: storico Q&A

**Rotte**:
- `GET /api/app/hal/knowledge/status` → stato indice
- `POST /api/app/hal/knowledge/reindex` → forza reingest
- `POST /api/app/hal/knowledge/ask` → domanda (streaming SSE)
- `GET /api/app/hal/knowledge/history` → storico sessioni utente

---

## 🧩 Strategia di chunking per il manuale (v0.1)

**Regola cardine**: **1 voce HAL YAML = 1 chunk indipendente**.

Motivi:
1. Ogni voce è **già atomica** (domanda naturale + a_cosa_serve + quando_si_usa + passi + errori_comuni + permessi).
2. Ogni voce è **già ottimizzata per query semantica** (`domanda_naturale` è la classe di query attesa).
3. Un chunk = una risposta completa → nessun rischio di "risposta tagliata a metà".
4. Chunk piccoli (media ~1.5 KB) → matrice TF-IDF sparsa, retrieval veloce.

**Struttura testo del chunk** (concatenazione predefinita per l'ingestion):

```
[TITOLO] {titolo}
[MODULO] {modulo}
[DOMANDA] {domanda_naturale}
[A COSA SERVE] {a_cosa_serve}
[QUANDO SI USA] {quando_si_usa}
[PASSI]
- {passo_1}
- {passo_2}
...
[ERRORI COMUNI]
- {problema_1} → {soluzione_1}
...
[PERMESSI]
- {permesso_1}
- {permesso_2}
...
[TAGS] {tag1, tag2, ...}
```

**Metadati preservati** (per filtering/boosting):
- `id`, `modulo`, `capitolo`, `livello`, `pubblico`, `tags`, `correlati`

---

## 📇 Index statico — `hal-index.json`

**Cos'è**: catalogo delle 56 voci con metadati e MD5 (no contenuto full).
**A cosa serve**:
- Lookup rapido lato frontend (autocomplete, "voci correlate").
- Fingerprint per invalidazione cache (`content_md5` per voce, `md5` per file).
- Base per lo script di ingestion (itera l'index, carica la voce completa dal `.yaml` sorgente).

**Snapshot corrente** (`generated_at` nel file):

```json
{
  "version": "v0.6-cap10",
  "stats": {
    "totale_voci": 117,
    "per_capitolo": {"01": 10, "02": 8, "03": 15, "04": 12, "05": 11, "06": 12, "07": 12, "08": 12, "09": 12, "10": 13},
    "per_modulo":   {"Primo accesso": 10, "Dashboard": 8, "Immobili": 15, "Clienti": 12, "Match": 11, "Portali": 12, "Fascicolo": 12, "Sito web": 12, "Virtual Staging": 12, "HAL Agent": 13},
    "per_livello":  {"base": 83, "intermedio": 34},
    "per_pubblico": {"titolare": 117, "agente": 102, "segreteria": 68},
    "totale_correlati": 274,
    "totale_tags_unici": 289
  }
}
```

**Regenerazione dell'index** (ogni volta che aggiungi/modifichi voci):

```bash
cd /app && python3 -c "
import yaml, json, hashlib, os
from datetime import datetime, timezone

HAL_DIR = '/app/memory/manuale/hal'
files = sorted(f for f in os.listdir(HAL_DIR) if f.endswith('.yaml') and f[0].isdigit())
corpus = {
    'generated_at': datetime.now(timezone.utc).isoformat(),
    'version': 'v0.1-cold-start',
    'source_files': [], 'voci': [],
    'stats': {'totale_voci': 0, 'per_capitolo': {}, 'per_modulo': {},
              'per_livello': {}, 'per_pubblico': {}},
}
# ... (vedi script inline in b2c CHANGELOG 2026-08-06)
"
```

*(Lo script completo è nella pipeline di sviluppo interno; lo esegue il main agent al momento della creazione dell'index.)*

---

## 🚀 Come indicizzare le voci nel motore RAG

### Opzione A (raccomandata) — Aggiungere il loader YAML in `hal_knowledge.py`

`hal_knowledge.py` attualmente indicizza solo file `.md` in `memory/`. Per includere le voci del manuale serve un piccolo add-on nella funzione `ingest_corpus`:

```python
# In hal_knowledge.py, dentro ingest_corpus():
# ... dopo aver processato i file .md ...

# --- NEW: manuale HAL YAML (chunk = 1 voce atomica) --------------------
HAL_YAML_DIR = MEMORY_ROOT / "manuale" / "hal"
for yaml_file in sorted(HAL_YAML_DIR.glob("*.yaml")):
    if yaml_file.name.startswith("hal-index"):
        continue
    with yaml_file.open("rb") as f:
        raw = f.read()
    file_md5 = hashlib.md5(raw).hexdigest()
    data = yaml.safe_load(raw.decode("utf-8"))
    for v in data.get("voci", []):
        chunk_text = _render_voce_hal(v)   # helper dedicato
        chunks.append({
            "file": yaml_file.name,
            "section": v["modulo"],
            "chunk_id": v["id"],
            "text": chunk_text,
            "md5_source": file_md5,
            "metadata": {
                "id": v["id"],
                "modulo": v["modulo"],
                "livello": v["livello"],
                "tags": v["tags"],
                "correlati": v.get("correlati", []),
                "domanda_naturale": v["domanda_naturale"],
            },
        })
```

**Helper `_render_voce_hal(v)`**: produce il testo di chunk secondo la struttura documentata sopra (vedi "Struttura testo del chunk").

**Impatto**:
- 56 chunk aggiuntivi → matrice TF-IDF cresce ma resta sotto i 200 chunks totali (attualmente ~80 con solo i `.md`).
- Nessuna nuova dipendenza (`yaml` è già usato altrove).
- Idempotenza garantita da `md5_source` per file + `chunk_id` per voce.

### Opzione B (script standalone) — Se non vuoi toccare `hal_knowledge.py`

Uno script `scripts/ingest_manual_hal.py` che:
1. Legge i YAML manuale.
2. Chiama `POST /api/app/hal/knowledge/reindex?include_manual=true` (previa piccola modifica endpoint).
3. Riporta il risultato.

**Preferenza raccomandata**: Opzione A (integrata, unica sorgente di verità).

---

## 🚦 Stato UI HAL Knowledge

**Pagina attuale** (`HalKnowledgePage.jsx`): funzionante per admin/agente. Corpus attuale = solo file `.md` in `memory/` (PRD, ROADMAP, DECISIONS, CHANGELOG, ecc.).

**Banner aggiunto in questo TASK**:
- Se il corpus manuale HAL YAML **non è ancora indicizzato** (nessun chunk con `file` che finisce in `.yaml`), la pagina mostra in alto:
  > 📖 **Corpus manuale in indicizzazione** — Le 56 voci del Manuale Operativo (Cap. 1-5) saranno disponibili a breve. Nel frattempo HAL Knowledge risponde già su PRD, ROADMAP, DECISIONS e altri documenti tecnici.
- Il banner scompare automaticamente non appena l'ingestion delle voci YAML è completata (verifica lato server nell'endpoint `/status`).

---

## ✅ 5 Query di test (per validare il retrieval)

Prima di dichiarare il cold start "attivo", eseguire manualmente queste 5 query dalla pagina HAL Knowledge (o via `POST /api/app/hal/knowledge/ask`) e verificare che il chunk **top-1** ritornato corrisponda all'`id` atteso.

### Query 1 · Eliminazione cliente con vincoli

- **Domanda**: *"Come cancello un cliente che ha immobili in carico?"*
- **Voce attesa (top-1)**: `clienti.archiviare-eliminare`
- **Contesto attivato**: passi "il sistema blocca l'eliminazione con il messaggio 'Impossibile eliminare: N immobile/i in carico'" + soluzione riassegna/rimuovi collegamento.
- **Confidence attesa**: ≥ 0.20 (high)

### Query 2 · Privacy avanzata

- **Domanda**: *"Cosa vede un anonimo di un immobile marcato L3?"*
- **Voce attesa (top-1)**: `immobili.privacy-4-livelli-cosa-sono` o `immobili.privacy-scegliere-livello`
- **Contesto attivato**: matrice L1/L2/L3/L4 + soglia minima.
- **Confidence attesa**: ≥ 0.20 (high)

### Query 3 · Interpretazione temperatura

- **Domanda**: *"Perché un cliente è marcato ROVENTE?"*
- **Voce attesa (top-1)**: `match.scala-temperature` o `clienti.temperatura-lead-scoring`
- **Contesto attivato**: range 85-100 punti + significato + azione tipica ("chiama entro 24 ore").
- **Confidence attesa**: ≥ 0.20 (high)

### Query 4 · Troubleshooting operativo

- **Domanda**: *"Perché la pagina Match è vuota?"*
- **Voce attesa (top-1)**: `match.zero-match`
- **Contesto attivato**: checklist 5 punti (bozze, preferenze, filtro score, tipi cliente, coerenza portafoglio).
- **Confidence attesa**: ≥ 0.20 (high)

### Query 5 · Import complesso

- **Domanda**: *"Ho un file Excel disordinato del vecchio CRM, come lo importo?"*
- **Voce attesa (top-1)**: `clienti.smart-import-ai`
- **Contesto attivato**: formati supportati (.csv/.xlsx/.vcf/.txt) + limiti (5 MB, 500 righe) + passi confidenza.
- **Confidence attesa**: ≥ 0.20 (high)

### Criteri di accettazione cold start v0.1

- **5/5** query devono avere la voce attesa nel **top-3** (non richiesto top-1 stretto).
- Almeno **4/5** devono superare confidence 0.20 (high).
- **0/5** deve ritornare "insufficient_context".
- Se ≥2 query falliscono → analizzare TF-IDF vocab (probabilmente serve espandere stopword italiane o preprocess).

---

## 🚫 Cosa NON è in scope di questo TASK B

- ❌ Chiamare LLM per generare embeddings (TF-IDF resta la scelta).
- ❌ Modificare il chunk strategy per i `.md` esistenti.
- ❌ Reindex globale in produzione (l'attivazione va confermata dal Founder).
- ❌ Aggiungere Cap. 6+ al corpus (arriveranno con l'avanzamento del manuale).

---

## 📅 Prossimo giro

1. **Verifica**: Founder approva strategia sopra.
2. **Implementazione Opzione A** in `hal_knowledge.py` (piccolo commit di ~30 righe).
3. **Rigenerazione index** + **reindex manuale** → verifica delle 5 query test.
4. **Rimozione banner** "corpus in indicizzazione" quando `hal_knowledge_chunks` contiene ≥ 56 voci con `file` YAML.
5. Ogni nuovo capitolo del manuale → **rigenera index** + **reindex incrementale** (idempotente per MD5).

---

## 🗓️ Storico versioni

| Data | Versione | Note |
|------|:-:|------|
| 21-Nov-2026 | **v0.63-s1-a007-a006** | D-191 S1: Cap.03/20 + HAL lista date + gate API key · `api.s1-a007-a006` · commit `5582a64`. Reindex post-push. |
| 16-Nov-2026 | **v0.60-d173-pausa-b01-b02** | D-173 design B01/B02 chiusi · Cap.00/13/24 note target≠codice · HAL `api.design-d173-risanamento-b01-b02` · RIPRENDI_2026-11-16 · export `_export_audits/`. Reindex Founder post-merge (opz.). |
| 11-Nov-2026 | **v0.59-d165-closeout** | D-163 auto-KYC · D-164 Stripe reconcile · D-165 enter_url anti-403 · mensile/annuale waiting · Cap.00/01 + HAL. NEXT_SESSION contatori scadenze/crediti. Reindex post-merge. |
| 10-Dic-2026 | **v0.59-gtm06b-v5r2-wallet** | Cap.9 + Cap.19: dual-source crediti senza blend (`credit_source` organization|user), allocazione Main Admin filiale/collaboratore, ledger consume con `assignee_user_id` (GTM-06B / GTM-07 V5-R2). Nessuna nuova voce YAML (totale invariato). Reindex Founder post-commit. |
| 11-Nov-2026 | **v0.58-d161-login** | D-161: una password (register); forgot-password; Cap.00/01 + HAL sync; API=password deprecata. Reindex post-merge. |
| 11-Nov-2026 | **v0.57-d160-a038** | D-160 email/copy · A-038 · Cabina 3 passi. |
| 10-Nov-2026 | **v0.56-d158-reg-b2b** | Cap.01 registrazione gestionale D-157/D-158 (piano, KYC, API=password, logo vs sito, resume login). Cap.00 ponte D-153…D-158. `RIPRENDI_2026-11-11` · NEXT_SESSION. Reindex post-merge. |
| 09-Nov-2026 | **v0.55-d148-paperless** | D-148 / A-040: Perché OMNIA 4° tratto = documenti digitali. HAL `api.www-vetrina-landing` + Cap.00. Reindex post-merge. |
| 06-Nov-2026 | **v0.54-d147-kling-30cr** | Cap.23 listino Kling **D-147** 30 cr. Coda #93–#96 merged. Diario 06-Nov. Reindex post-merge. |
| 06-Nov-2026 | **v0.53-d146-www-vetrina** | Cap.00 `api.www-vetrina-landing` + Cap.01 §1.1 www. D-146 nav/scroll/CTA no Cerca casa. CHANGELOG/NEXT/diario. Reindex post-merge. |
| 05-Nov-2026 | **v0.52-d144-tre-layer** | Cap.17 tre layer dominio/sito/email + WHOIS .it. DECISIONS D-144. Reindex post-merge. |
| 05-Nov-2026 | **v0.51-d144-domain-whois** | Cap.17: WHOIS .it (D-144) anti falso NOT REGISTERED. DECISIONS/CHANGELOG. Reindex post-merge. |
| 05-Nov-2026 | **v0.50-d143-pwa-qr-area** | Cap.01: QR→Area Accedi/Crea + Installa + nav opaca. DECISIONS D-143 chiusura PR #104–#106. CHANGELOG/NEXT_SESSION/diario. Reindex post-merge. |
| 05-Nov-2026 | **v0.49-d142-pwa-scout** | Cap.01: tile Scarica app (PWA) al posto di HAL Legal; Scout in evidenza Cerca/Vendi. DECISIONS D-142. Reindex post-merge. |
| 05-Nov-2026 | **v0.48-d141-map-news** | Cap.01 home 4 tile + mappa Idealista. Cap.00 `api.portal-news-rss` + `api.cloud-search-bbox-map`. Cap.21 home non più ActionCard Valutatore nei tile. DECISIONS D-141 · D-139 note · CHANGELOG/NEXT_SESSION/diario. Reindex post-merge. |
| 04-Nov-2026 sera | **v0.47-d140-vendi-video** | Cap.18 flusso Vendi ordine+safety+video. Cap.23 Ken Burns in Vendi 1080p. HAL Cap.18/23 aggiornati. DECISIONS D-140 · CHANGELOG/NEXT_SESSION. Reindex post-merge. |
| 04-Nov-2026 | **v0.46-d138-idealista-inbox** | Cap.01 Esci B2C + tel/WA + messaggi. Cap.18 D-138 inbox/visite. Cap.00 `api.portal-providers-sandbox` (probe Tavily/Yousign). HAL Cap.18 +2 voci inbox/logout. DECISIONS D-138/D-139 (news backlog). Reindex post-merge. |
| 02-Nov-2026 | **v0.44-d135-b2c-vendi** | Cap.01 area B2C + D-135 account/agenzia. Cap.00 CSRF cross-site. Cap.10 HAL improve modello+timeout. Cap.18 flusso Vendi→moderazione. DECISIONS D-135 · main `a755560`+. **Reindex prod OK** (~973 chunks, manual HAL ~382+, `hal-index` v0.44). |
| 28-Ott-2026 | **v0.43-d134-google-oauth** | Cap.01 `primo-accesso.google-sign-in` · D-134 Client ID Web live · P-021 chiuso · `GOOGLE_AUTH.md`. Reindex post-merge. |
| 28-Ott-2026 | **v0.42-d131-d133-ops** | Cap.01 `primo-accesso.area-riservata-cloud` + password_reset D-132. Cap.18 SENDER_EMAIL production anti-sandbox. Cap.00 Vercel D-133 bake API URL. DECISIONS D-131/132/133 · merge #61–#64. Reindex post-merge. |
| 22-Ott-2026 | **v0.41-railway-security-rotation** | Cap.00 `api.railway-security-rotation`: disclosure Railway Variables, stato core DONE, residui YouTrust/Mongo, no screenshot secret. Runbook + NEW_AGENT_PROMPT · Cap.00 MD. Reindex post-merge. |
| 20-Ott-2026 | **v0.40-d130-clone-p0** | Cap.8 `sito.clone-d023-d130` + aggiornamento `sito.demo-a037`: clone = P0 (D-130), Brand Extractor ≠ clone, no SKU solo sito. Manuale §8.12 · DECISIONS D-130 · ASPETTI A-037. Reindex post-merge. |
| 19-Ott-2026 | **v0.39-d125-d128-pricing** | Cap.9 `staging.crediti-costo`: B2C **€1,49** (D-128) + Nano Banana; Cap.18 `notifiche.sell-doc-promo` + MD §18.7c **D-125** accesso atti. DECISIONS D-125/D-128 · PRICING_B2C v1.4. Reindex post-merge. |
| 14-Ott-2026 | **v0.38-d124-home-valuator-sell** | Cap.21 Valutatore: APE+piano obbligatori, PDF 1p, superfici reali. Cap.18: +`notifiche.sell-doc-promo` (rail SellPage). DECISIONS D-124 · PR #40 merge. Reindex post-merge. |
| 12-Ott-2026 | **v0.37-golive-vercel** | HAL Cap.00: +`api.vercel-fe-deploy` · update `api.railway-api-deploy` / `api.stripe-sandbox-cloud` (API `api.` + Vercel FE + DNS). Cap.00/19 MD · DNS/RAILWAY/VERCEL · DECISIONS D-074/D-123. Reindex Founder post-merge. |
| 12-Ott-2026 | **v0.36-stripe-railway-webhook** | HAL Cap.00: `api.railway-api-deploy` + `api.stripe-sandbox-cloud` webhook Railway (`omnia-railway-api` · 200 OK). Cap.00/19 MD · STRIPE_ONBOARDING. Reindex Founder post-merge. |
| 10-Ott-2026 sera | **v0.35-railway** | HAL Cap.00: +`api.railway-api-deploy` · update `api.cloud-secrets-vault` (Railway + Personal UI bug). Cap.00/19 MD · D-123 API live. Reindex Founder post-merge. |
| 09-Ott-2026 sera | **v0.34-d118-merged** | HAL Cap.00: D-118 MERGED su main (PR #12) · P-021/P-026 residui. Fascicolo su main. |
| 09-Ott-2026 sera | **v0.34-d118-close** | HAL Cap.00: D-118 residuo codice CHIUSO · pronto merge main · P-021/P-026 residui. Fascicolo aggiornato. |
| 09-Ott-2026 | **v0.33-onda-j** | HAL Cap.00: A–J GREEN · fascicolo D-118 · P-046…P-058 · coda «vai». Matrice `2026-10-09-onda-j.md` · `OMNIA_PORTALE_AUDIT_FASCICOLO.md`. |
| 09-Ott-2026 | **v0.33-onda-i** | HAL Cap.00: A–I GREEN · resilienza · P-046…P-053 aperti · prossimo Onda J. Matrice `2026-10-09-onda-i.md`. |
| 09-Ott-2026 | **v0.33-onda-h** | HAL Cap.00: A–H GREEN · GDPR/AI Act · P-037…P-045 · prossimo Onda I. Matrice `2026-10-09-onda-h.md`. |
| 09-Ott-2026 | **v0.32-onda-g** | HAL Cap.00 `api.portale-audit-program`: A–G GREEN · P-033…P-036 · prossimo Onda H. Matrice `2026-10-09-onda-g.md`. Reindex live. |
| 08-Ott-2026 sera | **v0.31-ops-portale** | HAL Cap.00: +`api.founder-ops-portale` · aggiorna Visura D-116 + portale-audit (A–E fatte, F=9 Ott). Cap. 00/19 MD · NEXT_SESSION. Reindex post-push. |
| 07-Ott-2026 (D-118) | **v0.30-portale-audit** | Cap. 00/19 + HAL Cap.00: +2 voci `api.cloud-environment-builds`, `api.portale-audit-program`. Programma audit portale start 8-Ott · bld-… ≠ secret. Reindex Founder post-merge. |
| 06-Ago-2026 | **v0.1-cold-start** | Prima stesura. hal-index.json generato su 56 voci Cap. 1-5. Strategia chunk = 1 voce YAML atomica. 5 query test documentate. |
| 06-Ago-2026 (sera) | **v0.2-attivato** | Opzione A applicata in `hal_knowledge.py` (loader YAML in `ingest_corpus`). 56 voci indicizzate come chunk atomici, 5/5 query PASS. |
| 06-Ago-2026 (notte) | **v0.2-cleanup** | CHANGELOG.md rimosso dal corpus (`hal_knowledge.py:CORPUS_FILES`) per rompere feedback loop TF-IDF. |
| 06-Ago-2026 (Cap. 6) | **v0.2-cap6** | Cap. 6 Portali/Publishing aggiunto (+12 voci → 68). |
| Feb-2026 (Cap. 7) | **v0.3-cap7** | Cap. 7 Fascicolo Immobile aggiunto (+12 voci → 80). Reindex live post-push. |
| Feb-2026 (Cap. 8) | **v0.4-cap8** | Cap. 8 Sito web agenzia aggiunto (+12 voci → 92). Reindex live post-push. |
| Feb-2026 (Cap. 9) | **v0.5-cap9** | Cap. 9 Virtual Staging aggiunto (+12 voci → 104). Reindex live post-push. |
| Feb-2026 (Cap. 10) | **v0.6-cap10** | Cap. 10 HAL Agent CRM aggiunto (+13 voci → 117). Convenzione naming Fase 0: HAL nel manuale, `al_*` nel codice invariato. |
| Feb-2026 (G-bis) | **v0.6.1-cap10-gbis** | Micro-fix retrieval Cap. 9 `staging.crediti-costo` (+8 tag, +1 correlato, domanda_naturale estesa, a_cosa_serve arricchito con "prezzo render"). Nessun voce aggiunta, totale resta 117. |
| Feb-2026 (Cap. 11) | **v0.7-cap11** | Cap. 11 Mutui comparatore aggiunto (+12 voci → 129). Reindex live post-push. |
| Feb-2026 (H-bis) | **v0.7.1-cap11-hbis** | Fix onestà D-051 Cap. 11: 9→**8 banche distinte** (banks_count=8 in /mutui/config), 11→**9 offerte Consap**, ING NON Consap (né Fisso né Variabile). Voce rinominata `mutui.offerte-14-banche-9` → `mutui.offerte-14-banche-8`. |
| Feb-2026 (Cap. 12) | **v0.8-cap12** | Cap. 12 HAL Knowledge (meta-doc del RAG stesso) aggiunto (+13 voci → 142). Copertura hal_knowledge.py (617 righe) + HalKnowledgePage.jsx (307 righe): TF-IDF + Gemini 3 Flash Preview, corpus 7 file + Cap. 1-11, CHANGELOG.md escluso (B-ter), soglie confidence 0.08/0.20, storico per-utente, reindex super_admin idempotente. Distinzione D-040 fra HAL Knowledge / HAL Agent CRM / HAL Legal. |
| Feb-2026 (Cap. 13) | **v0.9-cap13** | Cap. 13 Team & Ruoli / Collaboratori aggiunto (+13 voci → 155). Copertura `invites.py` (286 righe) + `agencies.py` (180 righe) + `MembersPage.jsx` (225 righe) + `InviteMemberModal.jsx` (134 righe) + `AcceptInvitePage.jsx` (186 righe): magic-link invite 7gg, ruoli agency_admin/agent (segreteria = concetto operativo), stati pending/accepted/revoked/expired, upgrade role solo se client. |
| Feb-2026 (Cap. 14) | **v0.10-cap14** | Cap. 14 Import XML / Migrazione da altro gestionale aggiunto (+13 voci → 168). Copertura `xml_import.py` (192 righe) + `universal_xml.py` (546 righe) + `ImportXmlPage.jsx` (341 righe): flusso 2 fasi Preview→Commit, session TTL 10min in-memory, dedupe per reference_code, dry-run, tabelle mapping (TYPE_CODE_MAP 18 codici, ENERGY_CODE_MAP 19, OPERATION_CODE_MAP 6, FEATURE_KEYWORDS 25), zero riferimenti a competitor, limiti v1 esplicit (no CSV, no sync, no rollback batch). |
| Feb-2026 (Cap. 15) | **v0.11-cap15** | Cap. 15 Social Publisher (FB Page + IG Business + Telegram) aggiunto (+14 voci → 182). Copertura `social_publisher.py` (578 righe) + `SocialPublisherPage.jsx` (470 righe): white label D-041 (ogni post sotto la Pagina/Bot dell'agenzia), credenziali AES-GCM cifrate, on-demand push (no scheduling), Meta Graph v20 + Telegram Bot API, caption default 5-righe con emoji, audit `social_posts`, limiti v1 (no X/LinkedIn/TikTok, no carosello/video, no analytics engagement, no bulk publish). |
| Feb-2026 (Cap. 16) | **v0.12-cap16** | Cap. 16 Compliance Portali (validatore HARD/SOFT deep-dive normativo) aggiunto (+14 voci → 196). Copertura `shared/validators/compliance.py` (171 righe) + `publishing.py` compliance endpoint + `sync_engine.py` filter + `PublishingPage.jsx` modale inline: 5 regole HARD → 7 codici, 4 SOFT, 14 classi APE ammesse, feed vs sync, ghost label `missing_rent` documentata onestamente, distinzione da Cap. 6 operativo. |
| Feb-2026 (Cap. 17) | **v0.13-cap17** | Cap. 17 Domain Vault (sovranità digitale D-054) aggiunto (+15 voci → 211). Copertura `domain_vault.py` (155 righe) + `custom_domain.py` (454 righe) + `domain_check.py` (359 righe): promessa D-054 (OMNIA never registers a domain), 3 componenti (sovereignty confirm + custom domain DNS TXT+CNAME + RDAP checker pubblico), audit trail append-only `domain_vault_events`, help-to-connect NON transfer. |
| Feb-2026 (Cap. 18) | **v0.14-cap18** | Cap. 18 Notifiche e attività aggiunto (+16 voci → 227). Copertura `shared/email/client.py` (117 righe · Resend + mock mode) + 7 template Resend (`welcome`, `password_reset`, `agency_invite`, `lead_notification`, `saved_search_alert`, `founders_welcome`, `founders_admin_notification`) + `apps/immoweb/cron.py` (saved-search trigger super_admin) + `apps/immocloud/saved_searches.py` (cron logic + digest HTML max 6 righe) + `frontend/src/components/ui/sonner.jsx` (toast). **Onestà D-051 estrema**: NO router `/notifications`, NO Bell icon, NO activity feed, NO push/SMS/WhatsApp, NO retry queue, NO webhook Resend, NO UI preferenze, `frequency` saved-search flag salvato ma cron ignora, `push` in schema `User.notification_channels` = dead code. 16 chunk YAML documentano email transazionali + toast + cron + audit trail interno (~10 collezioni non-UI) + limitazioni v1 esaustive. |
| 17-Sep-2026 (D-084) | **v0.14.1-cap18-privati** | Cap. 18 → **v1.2**: voce `notifiche.inquiry-annuncio-privato` (+1); lead_notification ristretto ad annunci agenzia; Cap. 23 Ken Burns split B2C free / agenzia 501→Kling (A-026); note Cap. 8 + Cap. 10 SellPage canali contatto. |
| 24-Sep-2026 (D-093) | **v0.14.2-cap18-d093** | Cap. 18 → **v1.3**: voce `notifiche.d093-preferiti-stats` (+1); A-029 stats privato + A-030 alert preferiti ended; limitazioni allineate. |
| Feb-2026 (Cap. 19) | **v0.15-cap19** | Cap. 19 Impostazioni agenzia aggiunto (+14 voci → 241). Copertura `SettingsPage.jsx` (358 righe) + `apps/immoweb/agencies.py` (180 righe · GET/PATCH `/agencies/me`) + `shared/models/agency.py` (305 righe · AgencyInDB/AgencyUpdate + 5 sotto-schemi) + `BillingPage.jsx` (235 righe) + `apps/billing/routes.py` (473 righe) + `apps/billing/plans.py` (LAUNCH Founders €49/€99/€249/€299 + POST_TRACTION €79/€179/€349/€499 + 6 credit packages €0,05/cred). **Onestà D-051**: v1 solo 5 sezioni anagrafica (identità/fiscale/indirizzo/contatti/modalità sito), 3 template omnia stub "presto disponibile", NO uploader logo/color picker, campi schema-only (logo_url/primary_color/accent_color/REA/FIAIP/contact.website/country/plan_type/group_id/branch_code), NO validazione P.IVA/CF/CAP/telefono/geocoding, NO transfer ownership (owner_id immutabile), NO audit trail settings, toast success = banner embedded (NON sonner Cap. 18). Team/API Keys/Domain/Notifiche/Billing = pagine SEPARATE. |
| Feb-2026 (Cap. 20) | **v0.16-cap20** | Cap. 20 API Keys e integrazioni (Track B / API Gateway) aggiunto (+14 voci → 255). Copertura `ApiKeysPage.jsx` (351 righe) + `apps/immoweb/api_keys.py` (199 righe · router `/api/app/api-keys`) + `apps/v1/gateway.py` (Bearer consumer `/api/v1/*`) + `shared/auth/api_key.py` (issuance/hash/require_api_key) + `shared/models/api_key.py` (ApiKeyInDB/Public/Create/IssueResponse). **Onestà D-051 pricing dual-track**: Track B = €0,03/cred vs Track A = €0,05/cred (wallet contabilmente separati). Endpoint `/api/v1/*` documentati con costi (valuator 5, mortgages 1, legal 3, feed/me/health 0, staging ~15). Plaintext `omk_live_<28chars>` show-once + hash SHA-256. NO auto-ricarica Stripe (top-up manuale), NO UI usage detail, NO reportistica per-partner, NO rate limit, NO scoping endpoint, NO IP whitelist, NO webhook, NO rotazione. Widget embed via `<script data-key data-widget>`. |
| 24-Set-2026 (A-028g/h/i HAL) | **v0.26-a028-ghi** | Cap.2 Attività follow-up · Cap.10 Conferma e applica (`hal.improve-conferma-applica`) · Cap.18 distinzione Attività CRM vs A-018 feed · Cap.3 `immobili.hal-conferma-applica` · reindex live · NEXT_SESSION ripresa. |
| 21-Set-2026 (import A–E) | **v0.24-import-forme** | Hub tutte le forme A–E + HAL `import.tutte-le-forme` · smoke Cap.14 query unica · fixture `backend/tests/fixtures/import/`. |
| 21-Set-2026 (import A UX) | **v0.25-import-preview-agent-history** | Cap.14/3 + hub: warning foto (rif./URL deboli), Assegna agente (`listing_agent_id`), Storico `GET /import/jobs`, publish ImmobilCloud/MLS, dry-run would-be, parser `url_foto_N`. HAL +3 voci (`import.warning-foto`, `import.assegna-agente`, `import.storico-jobs`) → Cap.14 = 17 voci. |
| 19-Set-2026 (storage D-085) | **v0.23-storage-d085** | Quota 30/100/300 GB + extra €15 · meter · blocco upload · backup giornaliero · Cap.19. |
| 19-Set-2026 (cestino) | **v0.22-cestino** | Soft-delete immobili/clienti · pagina Cestino 30gg · Cap.3/4 linguaggio semplice · HAL `cestino.ripristinare` · purge cron. |
| 19-Set-2026 (gruppi+rotate) | **v0.21-gruppi-rotate** | Cap.20 §20.6bis Ruota chiave smarrita · Cap.24 v1.1 Real Estate Spa + ruoli Founder/admin · HAL `api-keys.ruota-chiave-smarrita` + voci gruppi.create/branch/ruoli · sim PASS report · fix is_active null + BranchSummary plan_type. |
| 18-Set-2026 (gestionale) | **v0.20-gestionale-18set** | Cap.15 Social: 6 canali (WA / WABA / GBP) · Cap.3 planimetrie JPEG/PDF · Cap.6 wizard slug/categoria/Compliance · `hal-index.json` 339 voci · CHANGELOG/GAP/NEXT_SESSION. |
| 18-Set-2026 (Cap. 21 align) | **v0.19-cap21-align** | Cap. 21 Valutatore allineato 100% al codice: PDF elegante OMNIA/white-label/hybrid · roll-forward prezzi FOI+trend · OUTLINE/MD/YAML aggiornati · `hal-index.json` rigenerato (`regenerate_hal_index.py`) · reindex live force=true · i18n IT/EN/ES senza claim «20.000 comuni OMI 2025». |

---

## 🚦 Smoke Cap. 14 — query `import.tutte-le-forme`

**Domanda**: *"Quali sono tutte le forme di import in OMNIA? XML, CSV, AI?"*  
**Voce attesa (top-1)**: `import.tutte-le-forme` (file `14-import-xml.yaml`)  
**Hub**: `memory/manuale/migrazione/00-hub-tutte-le-forme-import.md`  
**Accettabile top-3**: `import.cos-e`, `import.limitazioni-v1`, `clienti.smart-import-ai`  
**Confidence**: ≥ 0.08 (meglio ≥ 0.20)

Criteri smoke: top-1 `import.tutte-le-forme` **oppure** stesso file `14-import-xml.yaml` con sim ≥ 0.08.  
Hub: `memory/manuale/import/HUB.md`.

### Smoke aggiuntivi Cap. 14 (21-Set UX)

1. **"Perché Import XML mi avvisa sulle foto deboli?"** → `import.warning-foto`
2. **"Come assegno gli immobili importati a un agente?"** → `import.assegna-agente`
3. **"Dove vedo lo storico degli import della mia agenzia?"** → `import.storico-jobs`

---

## 🚦 Smoke Cap. 20 — 3 query attese dopo reindex

1. **"Come emetto una nuova API key OMNIA? Posso rileggerla dopo?"** → top-1 atteso `20-api-keys-integrazioni.yaml::api-keys.emissione-show-once`
2. **"Quanto costa un credito Track B? È diverso dai piani B2B?"** → top-1 atteso `20-api-keys-integrazioni.yaml::api-keys.pricing-track-b`
3. **"Quali endpoint /api/v1 esistono? Come autentico?"** → top-1 atteso `20-api-keys-integrazioni.yaml::api-keys.api-v1-endpoints`
4. **"Admin agenzia ha smarrito la API key: cosa fa il super admin? Ruotando perdo immobili?"** → top-1 atteso `20-api-keys-integrazioni.yaml::api-keys.ruota-chiave-smarrita` ✅ (19-Set sim ≥ 0.37)

Criteri smoke: top-1 chunk_id atteso OR **stesso file** `20-api-keys-integrazioni.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 19 — 3 query attese dopo reindex

1. **"Come cambio il nome della mia agenzia in OMNIA?"** → top-1 atteso `19-impostazioni-agenzia.yaml::settings.sezione-identita` (o `settings.cos-e`)
2. **"Perché non riesco a modificare le impostazioni? Sono agency_admin invitato."** → top-1 atteso `19-impostazioni-agenzia.yaml::settings.permessi-ownership` (o `settings.errori-comuni`)
3. **"Dove attivo un piano OMNIA? Come funzionano i Founders?"** → top-1 atteso `19-impostazioni-agenzia.yaml::settings.billing-pagina-separata`

Criteri smoke: top-1 chunk_id atteso OR **stesso file** `19-impostazioni-agenzia.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 18 — 3 query attese dopo reindex

1. **"Esiste una pagina Notifiche o una Bell icon in OMNIA?"** → top-1 atteso `18-notifiche-attivita.yaml::notifiche.cos-e` (o `notifiche.limitazioni-v1`)
2. **"Quali email invia OMNIA automaticamente?"** → top-1 atteso `18-notifiche-attivita.yaml::notifiche.email-panoramica`
3. **"C'è un feed attività recenti nella dashboard?"** → top-1 atteso `18-notifiche-attivita.yaml::notifiche.dashboard-vs-activity-feed`

Criteri smoke: top-1 chunk_id atteso OR **stesso file** `18-notifiche-attivita.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 17 — 3 query attese dopo reindex

1. **"OMNIA registra il mio dominio a nome suo?"** → `17-domain-vault.yaml::domain.d-054-promise`
2. **"Come collego il mio dominio al sito OMNIA?"** → `17-domain-vault.yaml::domain.custom-domain-flow` ⚠️ **collision Cap. 8**: `sito.custom-domain` vince (stessa `domanda_naturale`, chapter overlap). Da disambiguare in task futuro.
3. **"Come verifico chi possiede un dominio prima di iscrivermi?"** → `17-domain-vault.yaml::domain.domain-checker-pubblico`

Criterio: top-1 chunk_id atteso OR **stesso file** `17-domain-vault.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 13 — 3 query attese dopo reindex (Fix RAG Feb 2026)

1. **"Come invito un collega nella mia agenzia?"** → top-1 atteso `13-team-ruoli.yaml::team.invitare-membro`
2. **"Quali ruoli posso assegnare a un collaboratore quando lo invito?"** → top-1 atteso `13-team-ruoli.yaml::team.ruoli-disponibili`
3. **"Posso rimuovere un membro dal team? Posso cambiare ruolo?"** → top-1 atteso `13-team-ruoli.yaml::team.limitazioni-v1` (dopo micro-fix Feb 2026 · pre-fix vinceva `ASPETTI_DA_APPROFONDIRE.md::71`)

Criteri smoke: top-1 chunk_id atteso OR **stesso file** `13-team-ruoli.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 14 — 3 query attese dopo reindex (Fix RAG Feb 2026)

1. **"Come importo immobili da un file XML del vecchio gestionale?"** → top-1 atteso qualunque chunk di `14-import-xml.yaml` (post fix Pattern B: `immobili.importare-xml` di Cap. 3 depreca)
2. **"Come evito di importare due volte lo stesso immobile via XML?"** → top-1 atteso `14-import-xml.yaml::import.dedupe`
3. **"Cosa NON fa Import XML? Posso usarlo per CSV o sync automatica?"** → top-1 atteso `14-import-xml.yaml::import.limitazioni-v1`
4. **"Quali sono tutte le forme di import in OMNIA? XML, CSV, AI?"** → top-1 atteso `14-import-xml.yaml::import.tutte-le-forme` (hub `memory/manuale/migrazione/00-hub-tutte-le-forme-import.md`)

Criteri smoke: top-1 chunk_id atteso OR **stesso file** `14-import-xml.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 15 — 3 query attese dopo reindex (Fix RAG Feb 2026)

1. **"Come pubblico un immobile su Facebook e Instagram con un click?"** → top-1 atteso `15-social-publisher.yaml::social.pubblicare-immobile`
2. **"Su quali social posso pubblicare? Ci sono X/Twitter, TikTok o LinkedIn?"** → top-1 atteso `15-social-publisher.yaml::social.canali-supportati`
3. **"Il Social Publisher supporta scheduling analytics o LinkedIn?"** → top-1 atteso `15-social-publisher.yaml::social.limitazioni-v1` (dopo micro-fix Feb 2026 · pre-fix vinceva `social.collegamenti`)

Criteri smoke: top-1 chunk_id atteso OR **stesso file** `15-social-publisher.yaml` · sim ≥ 0.08.

---

## 🚦 Smoke Cap. 16 — 3 query attese dopo reindex

1. **"Quali campi devo compilare per passare compliance HARD?"** → top-1 atteso `16-compliance-portali.yaml::compliance.mapping-campi-immobile`
2. **"Perché un affitto risulta prezzo mancante?"** → top-1 atteso `16-compliance-portali.yaml::compliance.hard-prezzo-canone` (o `compliance.affitto-vs-vendita`)
3. **"Differenza fra violazione HARD e warning SOFT?"** → top-1 atteso `16-compliance-portali.yaml::compliance.soft-warning-qualita` (o `compliance.panoramica-validatore`)

Criteri smoke (post reindex Founder): top-1 chunk_id atteso OR **stesso file** `16-compliance-portali.yaml` · sim ≥ 0.08 (`CONFIDENCE_MIN`).

---

## 🚦 Smoke Cap. 11 — 3 query attese dopo reindex

1. **"Cos'è il Comparatore Mutui di OMNIA?"** → top-1 atteso `11-mutui-comparatore.yaml::mutui.cos-e`
2. **"Come viene calcolato il TAEG del mutuo?"** → top-1 atteso `11-mutui-comparatore.yaml::mutui.motore`
3. **"OMNIA è mediatore creditizio?"** → top-1 atteso `11-mutui-comparatore.yaml::mutui.disclaimer-tub` (risposta: **no**, art. 128-sexies TUB)

---

## 🚦 Smoke Cap. 9 — 1 query di verifica G-bis

Da eseguire dopo reindex per verificare la fix retrieval:

- **"Quanto costa un render Virtual Staging?"** → top-1 atteso **`09-virtual-staging.yaml::staging.crediti-costo`** (era `07-fascicolo-immobile.yaml::fascicolo.staging-nel-fascicolo` a sim 0.334 pre-fix). Confidence attesa ≥ 0.20.

---

## 🚦 Smoke Cap. 10 — 3 query attese dopo reindex

1. **"Cos'è HAL Agent in OMNIA?"** → top-1 atteso `10-hal-agent-crm.yaml::hal.cos-e`
2. **"A cosa serve il pulsante 'Migliora con HAL' nei form?"** → top-1 atteso `10-hal-agent-crm.yaml::hal.improve-titolo-descrizione` (o `hal.improve-conferma-applica`)
3. **"HAL può modificare da solo titolo e descrizione?"** → top-1 atteso `10-hal-agent-crm.yaml::hal.improve-conferma-applica` (risposta: no, Conferma e applica + audit)
4. **"Cosa NON può fare HAL Agent?"** → top-1 atteso `10-hal-agent-crm.yaml::hal.limiti-cosa-non-fa`

Confidence attesa ≥ 0.15.

## 🚦 Smoke Cap. 2 — Attività (A-028h)

1. **"Dove gestisco i follow-up e le attività della giornata?"** → top-1 atteso `02-dashboard.yaml::dashboard.attivita-follow-up`

---

## 🚦 Smoke Cap. 9 — 3 query attese dopo reindex

1. **"Come faccio un render Virtual Staging?"** → top-1 atteso `09-virtual-staging.yaml::staging.lanciare-render` (o `staging.cos-e` / `staging.b2c-vendi`)
2. **"Quanto costa un render Virtual Staging?"** → top-1 atteso `09-virtual-staging.yaml::staging.crediti-costo`
3. **"Posso rimuovere il watermark 'Render virtuale OMNIA'?"** → top-1 atteso `09-virtual-staging.yaml::staging.watermark` (risposta: **no**, obbligatorio AGCM + Art. 21)
4. **"Perché lo staging non deve inventare porte?"** → top-1 atteso `09-virtual-staging.yaml::staging.fedelta-architettonica`
5. **"Come faccio lo staging da Vendi su ImmobilCloud?"** → top-1 atteso `09-virtual-staging.yaml::staging.b2c-vendi`

Confidence attesa ≥ 0.15 su tutte e 3.

---

## 🚦 Smoke Cap. 8 — 3 query attese dopo reindex

Da eseguire dalla UI HAL Knowledge (o via `POST /api/app/hal/knowledge/ask`) subito dopo il reindex forzato successivo al deploy del Cap. 8:

1. **"Come collego il mio dominio al sito OMNIA?"** → top-1 atteso `08-sito-web.yaml::sito.custom-domain`
2. **"Come estraggo il brand dal mio sito esistente?"** → top-1 atteso `08-sito-web.yaml::sito.brand-extractor`
3. **"Quali temi posso scegliere per il sito?"** → top-1 atteso `08-sito-web.yaml::sito.temi-disponibili`

Confidence attesa ≥ 0.15 su tutte e 3.

---

## 🚦 Smoke Cap. 7 — 3 query attese dopo reindex

Da eseguire dalla UI HAL Knowledge (o via `POST /api/app/hal/knowledge/ask`) subito dopo il reindex forzato successivo al deploy del Cap. 7:

1. **"Quali documenti servono per portare un immobile a rogito?"** → top-1 atteso `07-fascicolo-immobile.yaml::fascicolo.checklist-rogito`
2. **"Come funziona la stima AI mostrata nel Fascicolo?"** → top-1 atteso `07-fascicolo-immobile.yaml::fascicolo.stima-ai`
3. **"Il Fascicolo mi ordina l'APE se non ce l'ho?"** → top-1 atteso `07-fascicolo-immobile.yaml::fascicolo.ape-partner` (risposta chiara: **no**, partner "in valutazione").

Confidence attesa ≥ 0.15 su tutte e 3 (similarity range simile a Cap. 5/6).

---

## 🚦 Smoke governance / Dogfood C4 — 19-Nov-2026

1. **"Il ciclo C4 Dogfood è chiuso? Cosa manca per il dogfood completo?"** → top-1 atteso `00-api-codice.yaml::api.d175-c4-chiuso`
2. **"Quali regole valgono per il dogfood OMNIA?"** → top-1 atteso `00-api-codice.yaml::api.dogfood-step1`
3. **"Il Programma Master A+B è chiuso?"** → top-1 atteso `00-api-codice.yaml::api.master-ab-chiuso`

Criteri: stesso file `00-api-codice.yaml` · sim ≥ 0.08. Reindex obbligatorio dopo merge di questa voce.

---

## 🚦 Smoke MLS / PR #240 — 20-Nov-2026

1. **"A che punto è la PR 240 Deal e chat MLS? Si può mergiare?"** → top-1 atteso `00-api-codice.yaml::api.d175-pr240`
2. **"Dopo l'accettazione MLS cosa succede? Cos'è il mini-dossier?"** → top-1 atteso `27-mls-network.yaml::mls.collaborazioni-workspace`
3. **"Cos'è il Deal e dove chatto con l'altra agenzia?"** → top-1 atteso `27-mls-network.yaml::mls.deal-chat`

Reindex HAL consigliato dopo merge di queste voci (o su ambiente Dogfood se si testa retrieval).
