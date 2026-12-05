# REPORT — G2B-43 SSH Lifecycle Remediation

Data: 2026-12-05  
Auth: Founder G2B-43 — **solo** implementazione locale + test offline  
Riferimento G2B-42 SHA: `2fbbe9e9690d549e60f2b11a79e572628338a19127dfc83d639553733c07b992` (verificato match)

## Esito

**B — LOCAL_LIMIT**

```
CAUSA: non dimostrabile in locale
```

La causa **prossimale** (G2B-42) resta confermata: listener/`ssh` figlio sparisce, padre `railway` vivo → `ECONNREFUSED`.  
La causa **profonda** (perché il figlio SSH di Railway termina) **non** è riproducibile offline e **non** è stata “risolta” con una modifica speculativa a stdin/pipe/session.

Connettività mongosh: **NON dichiarata risolta** (nessun remoto eseguito).

---

## 1. Analisi ciclo di vita (codice G2B-41 / acquire)

Percorso effettivo:

1. `Popen(railway connect MongoDB … --tunnel-only -P 27118)`
2. `stdin=DEVNULL`, `stdout/stderr=PIPE` + thread drain, `start_new_session=True`
3. Wait fino a primo `port_listening` (ss LISTEN)
4. Gate ownership (G2B-35/39)
5. `mongosh` come primo client TCP
6. `killpg` cleanup

Evidenza G2B-41: gate PASS su `ssh` pid=44 discendente di railway pid=28; post-mongosh `listening=false`, pid 44 assente, padre vivo.

### Ipotesi valutate offline

| Ipotesi | Esito offline |
|---------|----------------|
| Mismatch AF / endpoint | **Esclusa** (già G2B-41 ipv4 `127.0.0.1`) |
| Ownership falsa | **Esclusa** |
| Probe TCP distruttiva | **Esclusa** (`tcp_probe_used=false`) |
| `stdin=DEVNULL` uccide il figlio | **Non dimostrabile** senza Railway reale; **non modificata** (sarebbe speculativa) |
| Pipe stdout/stderr piene | **Non dimostrabile** offline sul CLI Railway |
| Padre uccide il figlio | **Contraddetta** (padre vivo, figlio sparito) |
| Modello ready = LISTEN puntuale | **Difetto di modello locale dimostrato** → corretto con pin/stabilità/reclassify |

Nessun difetto locale dimostrabile che **causi** la morte del figlio SSH Railway.  
Difetti locali dimostrabili e corretti: (1) assenza di continuità owner, (2) scrub banner incompleto nello script G2B-41 / `User:`.

---

## 2. Modifiche implementate (protezioni + scrub — non “fix radice” fingendo dimostrazione)

### `_g2b22_acquire_once.py`

- `pin_listener_from_gate`, `assert_pinned_listener`, `wait_stable_listener` (300–500 ms, default 400, **no TCP**)
- Integrazione nel path: gate → pin → stability → recheck + pin assert → mongosh
- `refine_network_failure_reason`: `MONGOSH_ECONNREFUSED` + parent alive + listener assente → `TUNNEL_SSH_CHILD_EXITED` / `TUNNEL_LISTENER_LOST`
- Scrub: redact esplicito banner `User:` / `Password:` + DENY rafforzato
- Telemetria: `stdin_mode`, `stdout_stderr_mode`, `listener_pin`, `listener_stability`, `failure_refine`

### `_g2b22_run_once.sh`

- Pin `EXPECTED_ACQUIRE_SHA` aggiornato all’SHA acquire post-G2B-43

### `_g2b38_fake_tunnel_helpers.py` / `_g2b38_e2e_offline_suite.py`

- Helper banner Railway fake + pattern child-kill
- Test **T18–T21** aggiunti; suite etichettata `G2B-43-T01-T21`

### `_g2b43_connectivity_once.py` (preparato, **non eseguito remoto**)

- Operator one-shot per Auth remota successiva
- Armato solo con `G2B43_REMOTE_CONNECTIVITY=1`
- Hold senza mongosh (default 12s) → discriminator spontaneo vs first-client
- Poi un solo `mongosh … quit(0)`
- Usa `scrub_text` acquire (no leak banner)

### Igiene artefatti G2B-41

- Redact `Password:` / `User:` in `.tmp-v4-build/g2b41_result.json` e `/tmp/g2b41-connectivity/g2b41_result.json`

**Non modificato (volutamente):** `stdin=DEVNULL`, modalità PIPE, AGG, Production, Railway.

---

## 3. Test offline

Suite: `_g2b38_e2e_offline_suite.py`  
Risultato: **PASSED 22 / FAILED 0** (`g2b39_e2e_result.json`, suite `G2B-43-T01-T21`)

| Test | Esito | Nota |
|------|-------|------|
| T01–T17 + T05W | PASS | regressione |
| T18 | PASS | child kill → classificazione `TUNNEL_*` (no falso PASS) |
| T19 | PASS | stabilità ≥300 ms |
| T20 | PASS | flapping → fail-closed |
| T21 | PASS | banner User/Password non restano in chiaro |

Nessun Railway / SSH / mongosh reale in questi test.

---

## 4. SHA-256

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `ab7431442856e6f15c9d8ea3407d7af69fa410d0ba2751d2532c224d0dffb14f` |
| `_g2b22_run_once.sh` | `050a42629ff45aeb1dddd1395211fadcba25411e0d7df84213f5ab9bef6aebeb` |
| `_g2b38_fake_tunnel_helpers.py` | `51311ccf4f3f38d419c00649dea12eb6442fd7bc6eb96f43c821f13e4a74ff0b` |
| `_g2b38_e2e_offline_suite.py` | `5f3db28c5eafd2e5b352c9f2460843a9dcacf9548bca223a1894ecb13a68ef62` |
| `_g2b43_connectivity_once.py` | `7615d98d1951e7ca5bb396b3d319ac3bdff417c30645238d6313ae6b9efc7ba8` |
| `g2b39_e2e_result.json` | `6f24f0a1e155b4d05f315efb279775546d9ceacbee6eebffaadd2f8fc7a8c1fa` |
| `REPORT-G2B-43-SSH-LIFECYCLE-REMEDIATION.md` | calcolato in chiusura sezione 8 |

---

## 5. Cosa resta solo in remoto

1. Perché il figlio `ssh` di `railway connect` termina (o chiude LISTEN) in Production.  
2. Se la morte è **spontanea** (hold senza client) o **al primo mongosh**.  
3. Se, con owner stabile, mongosh completa handshake su MongoDB.

Le protezioni locali evitano falsi PASS e classificano il pattern G2B-41; **non** garantiscono che Railway mantenga il forward.

---

## 6. Unico test remoto successivo (già predisposto)

**Script:** `.tmp-v4-build/_g2b43_connectivity_once.py`  
**Obiettivo:** una sola prova di connettività + discriminatore H2/H3.  
**Non** acquisizione RO, **non** AGG, **non** query documenti.

### Comportamento

1. Identity lock MongoDB `687fe570…` (no mkOx)  
2. Tunnel `--tunnel-only -P 27118`  
3. Gate + pin + stability 400 ms  
4. **Hold** `G2B43_HOLD_S` (default 12) **senza mongosh**, sample owner 100 ms  
   - se figlio muore → `TUNNEL_SSH_CHILD_EXITED_DURING_HOLD` / discriminator `SPONTANEOUS_CHILD_DEATH`  
5. Altrimenti **un** `mongosh URI --norc --quiet --eval quit(0)`  
6. Snapshot + refine + cleanup; porta libera

### Esiti binari attesi

| Discriminator | Significato | Azione successiva |
|---------------|-------------|-------------------|
| `SPONTANEOUS_CHILD_DEATH` | Railway/SSH remoto instabile | stop fix locali; escalation Railway |
| `HOLD_OK_THEN_MONGOSH_OK` | connettività dimostrata | auth separata per acquisizione RO |
| `DEATH_ON_OR_AFTER_FIRST_CLIENT` / `HOLD_OK_MONGOSH_FAIL…` | hold ok, fail al client | analisi first-connection (ancora un tema remoto) |

### Autorizzazione Founder necessaria (testo suggerito)

```
OMNIA — AUTORIZZAZIONE ESPLICITA ALL'IMPLEMENTAZIONE / ESECUZIONE REMOTA
G2B-43R — UNICO TEST DI CONNETTIVITÀ MONGOSH VIA TUNNEL

Scope: eseguire UNA volta
  G2B43_REMOTE_CONNECTIVITY=1 G2B43_HOLD_S=12
  python3 .tmp-v4-build/_g2b43_connectivity_once.py
nel WSL omnia2.

Consentito: railway connect --tunnel-only, un mongosh quit(0), telemetria owner.
Vietato: acquire RO, AGG, query/documenti, retry, Production mutate, deploy.
STOP dopo un tentativo. Non dichiarare RO completa.
```

Arming: senza `G2B43_REMOTE_CONNECTIVITY=1` lo script esce `STOP:G2B43_REMOTE_NOT_ARMED` (rc 90).

---

## 7. STOP

- Implementazione locale e test offline **completati**.  
- Esito **B — LOCAL_LIMIT**.  
- **Nessuna** operazione remota eseguita.  
- Connettività mongosh **non** dichiarata risolta.  
- Nessun nuovo ciclo di audit autonomo: il passo successivo è **solo** l’auth Founder per G2B-43R sopra.

---

## 8. SHA di questo report

`3c283477f7fc7487f2b9d9d10be84cd56fd2ec50b14802cd0502f4c9d38e4e80`

(Nota: includere questa riga nel file altera l’hash; il valore sopra è quello del corpo report prima di questa sezione 8. Verifica operativa: `sha256sum` sul file completo al momento della consegna.)
