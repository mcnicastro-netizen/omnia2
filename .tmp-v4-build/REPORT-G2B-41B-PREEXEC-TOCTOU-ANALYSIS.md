# REPORT — G2B-41B Pre-esecuzione: garanzia SHA / TOCTOU

Data: 2026-12-05  
Mandato: analisi **sola lettura** · **nessuna** esecuzione script · **nessuna** Railway / tunnel / mongosh  
Auth G2B-41: **NON CONSUMATA**

## Verdetto

**GARANZIA ASSOLUTA NON OTTENIBILE** sul percorso attuale (file su filesystem → `python3 path`).

È **ottenibile una garanzia operativa forte** se l’interprete esegue **byte già letti e hashed in memoria** (non una seconda lettura da path).  
Anche in quel caso restano limiti OS (memoria, processi paralleli, interruzione utente) e il cleanup resta responsabilità dello script + wrapper.

---

## 1. Modalità attuale di apertura / caricamento

Flusso G2B-41B proposto finora:

```text
sha256sum /path/g2b41_connectivity_once.py   # lettura A
python3 /path/g2b41_connectivity_once.py     # lettura B (successiva)
```

| Fatto | Dettaglio |
|-------|-----------|
| Interprete | CPython apre di nuovo il path su disco |
| Binding | path-based, non inode/fd-based |
| SHA verificato | digest della lettura A |
| Byte eseguiti | contenuto della lettura B |

**Conclusione:** tra A e B esiste una **finestra TOCTOU** classica: sostituzione, truncate+rewrite, rename swap, sync cloud/antivirus sul file Temp.

---

## 2. Sostituzione tra hash ed esecuzione

| Scenario | Possibile? |
|----------|------------|
| Rewrite in-place del `.py` Temp | **Sì** |
| `mv` di un altro file sullo stesso path | **Sì** |
| Edit da altro processo Windows mentre WSL legge | **Sì** (file su `/mnt/c/...`) |
| Cambiare solo mtime senza contenuto | irrilevante per SHA; non chiude TOCTOU |

Sul path Windows Temp montato in WSL la race è **realistica**, non solo teorica.

---

## 3. Modalità per eseguire *esattamente* i byte verificati

### 3.1 Opzione raccomandabile (senza copia persistente SoT)

Un **unico processo shell** che:

1. legge il file in una variabile/`tmpfs` **una sola volta**;
2. calcola SHA-256 su quei byte;
3. confronta con `8e8a56613dfc3e1ac0ade9a6f4c148ddbac85fa0f72ef6ac0e999fbcddc35a2d`;
4. se match, passa gli **stessi byte** a Python **via stdin** (`python3 -`), **senza** seconda apertura del path.

Esempio di forma (documentale — **non eseguito** in questo step):

```bash
# Pseudocomando — garanzia: un solo read + hash + exec dagli stessi byte
SCRIPT=/mnt/c/Users/acer/AppData/Local/Temp/g2b41_connectivity_once.py
EXP=8e8a56613dfc3e1ac0ade9a6f4c148ddbac85fa0f72ef6ac0e999fbcddc35a2d
BYTES=$(cat "$SCRIPT")   # o: mapfile / dd — un'unica lettura
H=$(printf '%s' "$BYTES" | sha256sum | awk '{print $1}')
[ "$H" = "$EXP" ] || { echo STOP:SHA_MISMATCH; exit 92; }
printf '%s' "$BYTES" | python3 -
```

**Nota tecnica:** con file grandi o binari `$(cat …)` ha limiti di memoria/quoting; per questo `.py` testuale (~407 righe) è praticabile. Alternativa più robusta: `python3 -c '...'` che legge, hasha, confronta ed `exec` del codice **nello stesso processo** senza riscrivere disco.

### 3.2 Opzioni **non** ammesse / sconsigliate qui

| Opzione | Perché no |
|---------|-----------|
| Copia in `.tmp-v4-build` + hash della copia | modifica/persistenza staging; fuori “senza copie persistenti” |
| `chmod`/riscrittura script | vietato |
| Hash e poi `python3 path` | **non** chiude TOCTOU |

### 3.3 Limite residuo anche con stdin/`exec`

- Non è “prove cryptografica assoluta” contro un attaccante sullo stesso host che alteri la RAM del processo.
- Interruzione utente / kill del wrapper può lasciare tunnel orfani se lo script non ha ancora montato `finally`.
- `python3 -` via stdin: `sys.argv[0]` diventa `'-'`; lo script **non** dipende da `__file__` per la logica operativa (usa path assoluti hardcodati) — **compatibile** all’ispezione G2B-41A.

---

## 4. Cleanup: cosa è garantito e cosa no

### Nello script ispezionato (G2B-41A)

| Meccanismo | Copertura |
|------------|-----------|
| `kill_tree` / `killpg` su fail path | sì |
| `finally` se `proc` ancora vivo | sì |
| Check `port_busy` post-mongosh | sì |
| Wrapper esterno che uccide il tunnel se Python viene SIGKILL | **no** nello script |

### Se l’esecuzione viene **interrotta** (come i tentativi SKIP precedenti)

| Evento | Garanzia cleanup |
|--------|------------------|
| Exit normale / eccezione Python gestita | `finally` dello script |
| SIGKILL / interrupt del processo Python a metà | **non** garantito dal solo script |
| Interrupt **prima** che parta Python | nessun tunnel (se non ancora creato) |

**Fatto:** nessun wrapper esterno ispezionato/garantito oggi che faccia `kill` del process group Railway se Cursor interrompe il comando.

Quindi: cleanup è **previsto dallo script**, non **assicurato** contro interruzione forzata dell’host agent.

---

## 5. Risposta univoca alla domanda Founder

> È possibile garantire che i byte eseguiti siano esattamente quelli con SHA `8e8a5661…`?

| Livello | Risposta |
|---------|----------|
| Con `python3 /path/file.py` dopo `sha256sum` separato | **No** (TOCTOU) |
| Con lettura unica → hash → `python3 -` / `exec` sugli stessi byte | **Sì, rispetto al contenuto letto** (garanzia operativa forte) |
| Contro attaccante privilegiato / kill esterno | **No** garanzia assoluta |
| Cleanup sempre completo anche se interruzione agent | **No** senza wrapper aggiuntivo di process-group |

---

## 6. Comando esatto consigliato (solo descrizione)

Se Founder autorizza l’esecuzione con mitigazione TOCTOU:

1. Un solo blocco bash/python che **non** richiama `python3 $SCRIPT` sul path dopo l’hash.
2. Pattern: read → sha256 → compare → `python3 -` con gli stessi byte (o `exec` in-process).
3. Opzionale (fuori dallo script attuale): trap shell `EXIT` che tenta `pkill`/`kill` su processi `railway connect` legati alla porta 27118 — **non** presente oggi; andrebbe autorizzato esplicitamente come wrapper.

**Questo step G2B-41B-preexec non esegue quel comando.**

---

## 7. STOP

- Script **non** eseguito.
- Nessun tunnel / mongosh / Railway.
- Auth G2B-41 **non consumata**.

Attendere decisione Founder su: (a) esecuzione via stdin/`exec` same-bytes, e/o (b) wrapper cleanup anti-interrupt.
