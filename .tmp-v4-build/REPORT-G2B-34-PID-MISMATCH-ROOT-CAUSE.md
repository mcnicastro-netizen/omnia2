# REPORT — G2B-34 PID Mismatch Root Cause

Data: 2026-12-05  
Mandato: diagnosi locale `TUNNEL_LISTENER_PID_MISMATCH` (G2B-33) · **sola lettura** · **nessuna** Production  
Fonti: REPORT-G2B-33 · `g2b22_result.json` · `_g2b22_acquire_once.py` (gate G2B-31)

## Verdetto

**ROOT_CAUSE_CONFIRMED**

(Ambito confermato: *perché* il gate ha emesso `TUNNEL_LISTENER_PID_MISMATCH` e ha bloccato mongosh.)

**Non confermato** (e non assunto): che il PID “altro” fosse un figlio legittimo di Railway, oppure un processo estraneo. Le evidenze G2B-33 **non** registrano il PID proprietario del socket.

---

## 1. Evidenze G2B-33

| Campo | Valore |
|-------|--------|
| reason | `TUNNEL_LISTENER_PID_MISMATCH` |
| listening | true |
| pid_match | false |
| tcp_probe_used | false |
| proc_alive | true |
| owned_pid / gate pid / pgid | **81** |
| port | 27118 |
| mongosh / mongosh_invoked | false / false |
| cleanup | `terminated` (killpg su pgid 81) PASS |
| Identity / mkOx | PASS / non selezionato |

Significato operativo di `pid_match=false` nel codice: `ss -ltnp` ha prodotto una riga LISTEN su `:27118` contenente `pid=<X>` con **X ≠ 81**.

Lacuna evidenza: **X non è stato persistito** nel result → impossibile classificare X da artefatti soli.

---

## 2. Come il gate decide (codice)

### Estrazione PID da `ss` — `inspect_local_listener` L165–169

```165:169:.tmp-v4-build/_g2b22_acquire_once.py
            if pid is not None:
                if f"pid={pid}," in line or f"pid={pid})" in line:
                    pid_match = True
                elif "pid=" in line:
                    pid_match = False
```

- Match **solo** uguaglianza col PID del `Popen` (`railway connect`).
- Qualsiasi altro `pid=` sulla riga → `pid_match=False`.
- Assenza di `pid=` → `pid_match=None` (poi il gate **accetta**, L225 non scatta).

### Fail-closed — `pre_mongosh_tunnel_gate` L225–227

```225:227:.tmp-v4-build/_g2b22_acquire_once.py
    elif insp.get("pid_match") is False:
        reason = "TUNNEL_LISTENER_PID_MISMATCH"
        ok = False
```

### Asimmetria col ready e col cleanup

| Fase | Criterio ownership |
|------|-------------------|
| Ready (`port_listening`) | solo presenza LISTEN — **nessun** check PID |
| Gate pre-mongosh | LISTEN + **PID esatto == Popen.pid** |
| Cleanup `kill_owned_tree` | `os.killpg(pgid)` con `pgid = proc.pid` (`start_new_session=True`) — ownership a **process group** |

**Incongruenza dimostrata:** il cleanup assume un albero/sessione sotto 81; il gate rifiuta qualsiasi socket owner ≠ 81. Un listener su un discendente (stesso PGID, PID diverso) è compatibile col cleanup e **incompatibile** col gate attuale.

---

## 3. Relazione processi — cosa si può e non si può dimostrare

| Ipotesi | Stato |
|---------|--------|
| Il FAIL è dovuto al check di uguaglianza PID stretta su output `ss` | **CONFERMATO** (codice + `pid_match=false`) |
| Parsing `ss` generico (`pid=N,` / `pid=N)`) tipico di `users:(("bin",pid=N,fd=F))` | **coerente**; nessun indizio di malformato in G2B-33 (`inspection_error=null`) |
| Visibilità incompleta PID | **esclusa** per questo run: un PID **è** stato visto (altrimenti `pid_match` sarebbe `null` → PASS) |
| Listener = figlio/discendente Railway legittimo | **NON DIMOSTRATO** (PID owner assente dal JSON) |
| Listener = processo estraneo sulla 27118 | **NON DIMOSTRATO** (stessa lacuna) |
| Processo Railway 81 terminato prima del gate | **ESCLUSO** (`proc_alive=true`; cleanup `terminated`) |

Quindi: **non** si classifica automaticamente il PID diverso come figlio legittimo.

---

## 4. Limitazioni `ss` in WSL (contesto)

- `ss -ltnp` richiede spesso permessi adeguati per mostrare `users:(...)`; qui le ha mostrate.
- Il PID esposto è tipicamente il processo che detiene il fd del socket, **non** necessariamente il padre CLI.
- Toolchain multiprocesso (CLI Node/`railway` + helper SSH) rende frequente owner ≠ PID del `Popen` radice.
- Il gate attuale non consulta `/proc/<pid>/stat`, PGID, né albero genitori.

---

## 5. Soluzione minima raccomandata (**non implementata**)

Obiettivo: accettare listener del tunnel anche se su **discendente**, rifiutare owner **estraneo**, senza probe TCP (mongosh resta primo client).

### Criterio fail-closed proposto

1. Osservare LISTEN su porta (come oggi).  
2. Estrarre e **registrare** `listener_owner_pid` (oggi mancante — obbligatorio in evidenza).  
3. Classificare ownership:
   - `owner == owned_pid` → ACCEPT;
   - `owner` è **discendente** di `owned_pid` **oppure** condivide lo stesso **PGID/session** del tunnel (`start_new_session`) **e** `/proc/owner` è ancora vivo con starttime coerente → ACCEPT (figlio/helper);
   - `owner` presente ma **fuori** albero/PGID → `TUNNEL_LISTENER_FOREIGN_PID` FAIL;
   - `owner` assente in `ss` → mantenere policy esplicita (oggi: ACCEPT con `pid_match=null`); documentare rischio; preferibile FAIL-closed solo se Founder lo richiede in implementazione.
4. Anti PID-reuse: oltre al numero PID, verificare che il processo owner sia vivo e (se disponibile) `starttime` / appartenenza PGID al momento del gate.  
5. Allineare ready e gate allo stesso criterio ownership (oggi ready è più permissivo).  
6. Cleanup: restare su `killpg` del session leader (già allineato al modello a gruppo).

### Cosa non fare

- Non reintrodurre `tcp_ok` / connect+close pre-mongosh.  
- Non accettare “LISTEN=true” ignorando un PID chiaramente estraneo.  
- Non assumere “PID diverso ⇒ figlio Railway” senza verifica albero/PGID.

### Rischi / limiti

| Rischio | Mitigazione |
|---------|-------------|
| Accettare helper legittimo | PGID/descendant check |
| Accettare estraneo | reject se fuori albero/PGID |
| PID reuse | starttime + liveness |
| `ss` senza users | policy esplicita null-pid |
| Complessità `/proc` in WSL | test offline dedicati |

---

## 6. Test offline necessari (per futura auth implementazione)

| Caso | Atteso |
|------|--------|
| Listener posseduto dal PID diretto | PASS |
| Listener posseduto da figlio stesso PGID | PASS |
| Listener posseduto da processo estraneo | FAIL `FOREIGN` |
| Figlio/owner già terminato | FAIL-closed |
| PID non verificabile (`ss` senza users) | comportamento documentato (null policy) |
| `ss` assente/malformato | `INSPECTION_FAILED` |
| Cleanup killpg dell’intero gruppo | PASS |
| Zero `create_connection` nel gate | PASS (trap) |

---

## 7. File da modificare nel successivo intervento autorizzato

| File | Motivo |
|------|--------|
| `_g2b22_acquire_once.py` | ownership check (PGID/descendant), logging `listener_owner_pid`, allineamento ready/gate |
| test offline (nuovo o estensione G2B-31) | casi sopra |

Non toccare: AGG, launcher (salvo necessità non prevista), pin EXPECT, tunnel_lib V5, remote.

---

## 8. Sintesi

G2B-33 non è un fallimento di acquisizione a metà: è un **blocco corretto rispetto alla regola attuale**, ma la regola (PID socket == PID `Popen`) è **troppo stretta** rispetto al modello di cleanup a process group e alla realtà multiprocesso dei tunnel CLI.

Causa del mismatch signal: **CONFERMATA**.  
Identità del PID owner (figlio vs estraneo): **NON CONFERMATA** — serve correzione che registri e classifichi l’owner, più test offline, **prima** di nuova Production.

**Esito formale: ROOT_CAUSE_CONFIRMED**

STOP. Nessuna modifica codice. Nessuna Production.
