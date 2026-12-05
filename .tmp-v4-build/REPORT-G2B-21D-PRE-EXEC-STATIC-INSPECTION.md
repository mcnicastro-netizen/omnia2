# REPORT — G2B-21D Pre-Exec Static Inspection (SKIP LIVE)

Data: 2026-12-04  
Mandato: ispezione sola lettura post-SKIP — **nessuna esecuzione remota**, nessuna normalizzazione, nessuna modifica agli artefatti approvati  
Autorizzazione Founder G2B-21: **RICEVUTA ma NON CONSUMATA**

---

## 1. Contesto

È stato proposto (e poi interrotto/SKIP) un comando che:

1. normalizzava CRLF su `_g2b21_run_live_once.sh`;
2. eseguiva quel wrapper, che arma `G2B21_ALLOW_LIVE_TUNNEL` / `G2B21_LIVE_AUTH` e lancia `_g2b21_remote_tunnel_diag.py`.

Procedura corretta applicata: **non eseguire**, **non normalizzare**, ispezionare integralmente wrapper + script approvato + helper.

---

## 2. Artefatti e hash (sola lettura)

| Artefatto | SHA-256 osservato | Ruolo vs G2B-21C |
|-----------|-------------------|------------------|
| `_g2b21_remote_tunnel_diag.py` | `447e50ac6e28b27a726ac408dfc7491952d444b2a83223ecd0ca4f14115b9fb8` | **unico script APPROVATO** in G2B-21C · match esatto |
| `_g2b21_run_live_once.sh` | `40febeccd230709f20025b7ab46e52e69c94a816842beff613e7ab58fb6a94d3` | **NON presente** in G2B-21C · wrapper nuovo di sessione |
| `g2b_mongo_ro_tunnel_lib_v5_1_8.py` (staging + `/tmp`) | `9a0ce3c84f0370619925c460973a1b244df190799a9ad64a7e237eae54d0432b` | invariato vs G2B-21C |
| `g2b_mongo_ro_run_v5_1_8.sh` (staging + `/tmp`) | `6047fe3244f2f036d634438833b0be33413fffebd1c571a57c6fbd0c2cdd7b54` | invariato vs G2B-21C |

Conclusione hash: lo script diagnostico approvato **non è stato alterato**. Il wrapper live **non ha** hash di riferimento approvato.

---

## 3. Wrapper `_g2b21_run_live_once.sh` — ispezione integrale

Contenuto letto per intero (73 righe). Comportamento:

- verifica SHA dello script `447e50ac…` prima di procedere;
- check porta `27118` via `ss`;
- esporta `G2B21_ALLOW_LIVE_TUNNEL=1` e la formula auth G2B-21 esatta;
- `unset` di `G2B21_OFFLINE` / mock;
- esegue `python3 "$SCRIPT"` **una sola volta**;
- copia `g2b21_result.json` in staging;
- stampa solo chiavi sanificate del JSON risultato.

### Difetti / rischi del wrapper (bloccanti per usarlo senza ulteriore gate)

1. **Fuori perimetro G2B-21C**: non è stato accettato in G2B-21C; non può essere trattato come “versione approvata”.
2. **CRLF**: evidenza operativa precedente (`/usr/bin/env: 'bash\r'`) → file con terminatori Windows; una normalizzazione **cambierebbe** i byte e quindi lo SHA del wrapper. Non normalizzare finché non c’è accettazione esplicita del wrapper (o alternativa senza wrapper).
3. **Armamento live nel wrapper**: imposta i due env che sbloccano il tunnel nello script. Qualsiasi esecuzione del wrapper = consumo effettivo dell’auth G2B-21.
4. Non è lo script diagnostico: anche se “sembra corretto”, **non** sostituisce l’ispezione del percorso operativo approvato.

Verdetto wrapper: **NON APPROVATO per esecuzione** nello stato attuale.

---

## 4. Script approvato `_g2b21_remote_tunnel_diag.py` — gate e percorso tunnel

Lettura integrale confermata (999 righe). Hash = G2B-21C.

### Percorsi a `subprocess.Popen` (2 soli)

| # | Dove | Cosa | Condizioni |
|---|------|------|------------|
| 1 | `_offline_post_key_path` | mock listener locale `python3 -c` | solo `G2B21_OFFLINE` + `G2B21_MOCK_TUNNEL=1` |
| 2 | `_run_one_tunnel` | `railway connect MongoDB --tunnel-only -P 27118` | solo dopo tutta la catena live sotto |

### Catena obbligatoria prima del Popen railway

1. Integrity runner/tunnel_lib/CLI pin → altrimenti `return 10`
2. SSH preflight locale via `tunnel_lib preflight` → altrimenti `return 11`
3. `railway whoami` → altrimenti `return 12`
4. `ssh keys list` (personal + workspace) → decisione fail-closed
5. Gate chiave: solo `REGISTERED ∧ allow_tunnel` continua; altrimenti **`return 30`** (nessun relay/tunnel)
6. Offline branch esce prima del remoto
7. DNS/TCP relay; identity `omnia-api` / `production` / `MongoDB` pin IDs
8. Relay TCP fail → STOP senza tunnel
9. Porta 27118 busy → `return 18` senza tunnel
10. Live arm: `G2B21_ALLOW_LIVE_TUNNEL=="1"` **e** `G2B21_LIVE_AUTH` == formula letterale → altrimenti `return 31`
11. Poi **un solo** `_run_one_tunnel` (attempts=1, no retry)

Assenti: mongosh, query, acquire, keys add/remove, BatchMode/accept-new, selezione mkOx.

### Helper richiamati dallo script live

| Invocazione | Comando | Effetto remoto? |
|-------------|---------|-----------------|
| Integrity | hash file locali `/tmp` + CLI | no |
| Preflight | `python3 tunnel_lib preflight` | **no** (solo filesystem/PATH) |
| Classify | `python3 tunnel_lib classify --text …` | **no** (string match locale) |
| Diagnosi | `railway whoami`, `ssh keys list`, `list`, `status`, `service list` | sì (API Railway; previsti dallo script) |
| Tunnel | un solo `railway connect … --tunnel-only -P 27118` | sì (unico percorso Popen railway) |

`g2b_mongo_ro_run_v5_1_8.sh` è pin di integrità; **non** viene eseguito dallo script diagnostico in questo percorso.

`tunnel_lib` V5.1.8: sotto-comandi `preflight`/`classify` non invocano `railway connect`. I Popen interni sono solo nel ramo `mock` (non chiamato dallo script G2B-21). `plan` stampa argv senza eseguire.

---

## 5. CRLF / normalizzazione

| File | Impatto normalizzazione |
|------|-------------------------|
| `_g2b21_remote_tunnel_diag.py` | **Non toccare**. Hash G2B-21C già fissato; qualsiasi strip CR cambierebbe lo SHA e invaliderebbe l’approvazione. |
| `_g2b21_run_live_once.sh` | Ha CRLF (evidenza `bash\r`). Normalizzarlo altererebbe il suo SHA; inoltre il file non è approvato. |
| V5.1.8 runner/tunnel_lib | Hash match pin; non normalizzare. |

Regola: **nessuna normalizzazione** finché non c’è decisione Founder sul percorso di lancio.

---

## 6. Decisione sull’uso dell’autorizzazione G2B-21

| Domanda | Risposta |
|---------|----------|
| Auth G2B-21 ricevuta? | **Sì** |
| Auth consumata? | **No** |
| Tunnel / Railway live eseguiti in questo STEP? | **No** |
| MongoDB query/acquisizione? | **No** |
| Script `447e50ac…` ancora valido tecnicamente? | **Sì** (invariato, gate confermati) |
| Wrapper `_g2b21_run_live_once.sh` utilizzabile ora? | **No** — non in G2B-21C; CRLF; non ispezionato/approvato come SoT di lancio |
| Si può consumare G2B-21 adesso? | **Non tramite il comando SKIP-pato**. Serve un percorso di lancio **accettato** (es. invocazione diretta `python3 _g2b21_remote_tunnel_diag.py` con env armate, **senza** riscrivere lo script approvato; oppure approvazione esplicita di un wrapper LF verificato). |

---

## 7. Prossimo passo raccomandato (non eseguito)

1. Founder sceglie il veicolo di lancio:
   - **A**: invocazione diretta dello script `447e50ac…` con env `G2B21_ALLOW_LIVE_TUNNEL` + `G2B21_LIVE_AUTH` (nessun wrapper file); oppure
   - **B**: wrapper LF nuovo/riscritto, hash dichiarato, accettazione statica breve, poi esecuzione.
2. Solo dopo accettazione del veicolo: consumare G2B-21 con **un** tentativo.
3. Nessuna acquisizione MongoDB (resta fuori perimetro).

---

## 8. STOP

Nessun secondo tentativo. Nessuna query. Nessuna acquisizione. Nessuna modifica Railway/MongoDB.  
Autorizzazione G2B-21: **ancora valida e non consumata**.
