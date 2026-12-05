# REPORT — G2B-41C Static check: contesto esecuzione vs wrapper same-bytes

Data: 2026-12-05  
Mandato: verifica **statica** dello script G2B-41 · **nessuna** esecuzione · **nessuna** Railway/tunnel/mongosh  
Auth G2B-41: **NON CONSUMATA**

## Verdetto

**WRAPPER_COMPATIBLE**

Lo script ispezionato **non** dipende da `sys.argv`, `sys.path[0]`, import relativi o da `__file__` per la logica operativa.  
Il wrapper `compile`/`exec` con `__name__="__main__"` e `__file__` impostato al path originale è **ragionevole** e non richiede correzione dello script.

SHA script (rimisurato, non eseguito):  
`8e8a56613dfc3e1ac0ade9a6f4c148ddbac85fa0f72ef6ac0e999fbcddc35a2d` — invariato vs G2B-41A.

---

## 1. File esaminato

| Voce | Valore |
|------|--------|
| Path | `/mnt/c/Users/acer/AppData/Local/Temp/g2b41_connectivity_once.py` |
| Metodo | lettura/grep statici del sorgente |
| Esecuzione | **nessuna** |

---

## 2. Dipendenze da contesto “file principale”

| Elemento | Presente nel testo? | Uso operativo? |
|----------|---------------------|----------------|
| `sys.argv` | **No** | — |
| `sys.path` / `sys.path[0]` | **No** | — |
| `sys.exit` / altri `sys.*` | **No** | `import sys` è **non usato** (import residuale) |
| `__file__` | **No** | — |
| `__package__` | **No** | — |
| Import relativi (`from .x`) | **No** | solo import assoluti stdlib |
| `Path(__file__)` / `chdir` basato su script | **No** | — |
| `if __name__ == "__main__"` | **Sì** (L405–406) | richiede `__name__=="__main__"` nel `exec` |

Path usati: **assoluti** (`STAGING`, `ACQ_PATH`, `RAIL`, `OUT`) — indipendenti da cwd/`sys.path[0]`.

Caricamento acquire: `importlib.util.spec_from_file_location` + path assoluto — indipendente da `sys.path[0]`.

---

## 3. Implicazioni per il wrapper G2B-41C

| Requisito wrapper | Necessario? |
|-------------------|-------------|
| `__name__ = "__main__"` | **Sì** (altrimenti `main()` non parte) |
| `__file__ = path originale` | **Consigliato** (parity); **non** richiesto dalla logica attuale |
| Replicare `sys.argv` come `python3 /path/script.py` | **Non necessario** (nessun uso) |
| Inserire `dirname(script)` in `sys.path[0]` | **Non necessario** |
| `__package__ = None` | OK / irrilevante qui |

Differenza residua vs `python3 /path/script.py`: cosmetica (`sys.argv[0]` sarebbe `'-'` o `-c` se wrapper diverso) — **senza effetto** sul comportamento di questo script.

---

## 4. Porta / cleanup (richiamo al punto Founder)

| Affermazione | Stato |
|--------------|--------|
| `PORT_27118_FREE` ⇒ tutti i figli terminati | **Non equivalente** (solo assenza listener) |
| Script: `killpg` + `finally` | previsto; già documentato |
| Kill forzato dell’agent | limite residuo invariato |

Questa review **non** aggiunge garanzie di cleanup; conferma solo la compatibilità del contesto Python.

---

## 5. Conclusione operativa

- **Non** è necessario modificare lo script originale.  
- **Non** è necessario correggere il wrapper per `sys.argv` / `sys.path[0]`.  
- Il wrapper same-bytes con `__name__="__main__"` (e `__file__` opzionale) è **adeguato** per l’esecuzione G2B-41C.  
- Auth G2B-41 resta **non consumata**.

**STOP.** Nessuna esecuzione remota in questo step.
