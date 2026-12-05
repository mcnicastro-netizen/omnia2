# REPORT — G2B-44C SSH Identity Correction

Data: 2026-12-05  
Mandato: **sola preparazione locale** · correzione username SSH · **nessun** remoto  
Vincoli rispettati: no SSH, no `railway connect`, no mongosh, no API/GraphQL remote, no Production

## Esito

**CORREZIONE APPLICATA · REMOTO DISARMATO FINCHÉ MANCA IL SERVICE INSTANCE ID**

```
SERVICE_INSTANCE_ID_LOCALE: non disponibile
SERVICE_ID (687fe570…): NON valido come username SSH (rifiutato dallo script)
REMOTE_READY: NO
```

---

## 1. Errore corretto (G2B-44)

G2B-44 aveva pinato come SSH user il **Service ID** `687fe570-6b09-40e5-957e-7fac91f5c93e`.

Documentazione ufficiale Railway (confermata Founder): per servizio senza dominio pubblico lo username SSH è il **Service Instance ID**, distinto dal Service ID.

---

## 2. Ricerca locale del Service Instance ID

Fonti esaminate (solo locali): `g2b21_result.json`, `g2b19_fase_a_result.json`, `g2b18_identity_result.json`, altri JSON `.tmp-v4-build`, report G2B-43R/44.

| Candidato | Valore | Verdetto |
|-----------|--------|----------|
| Service ID MongoDB | `687fe570-6b09-40e5-957e-7fac91f5c93e` | **non** SI — identity servizio |
| Deployment ID | `40e01363-b61f-4c7e-8bec-c6e666b42250` | **non** SI |
| Runtime instance RUNNING | `1b4222d3-4d06-4a2f-a96a-a8b0c5a78288` | **non** SI (deployment instance) |
| GraphQL `serviceInstances.edges[].node.id` | — | **assente** negli stdout scrubbed (nodi senza campo `id` esplicito / non ricostruibile) |
| Campo `instanceId` / `serviceInstanceId` in artefatti | — | **nessun hit** |

**Conclusione:** il vero Service Instance ID **non** è ricavabile dalle evidenze locali. **Non inventato.**

---

## 3. Dove recuperarlo (Founder / dashboard)

Su Railway Dashboard:

1. Progetto **omnia-api**
2. Environment **production**
3. Servizio **MongoDB** (non MongoDB-mkOx)
4. `Ctrl+K` (command palette) → **Copy Service Instance ID**

Alternativa documentata: tasto destro sul servizio → Copy SSH Command (contiene lo stesso SI id come user).

**Dato da fornire a Cursor (una riga):**

`G2B44_SSH_USER=<service-instance-id-uuid>`

---

## 4. Modifiche allo script

File: `.tmp-v4-build/_g2b44_direct_ssh_once.py`

SHA-256:

`5e45d143e7d56c0511566dea08efde63a82a1c7364ec495290e83627c04d337a`

Cambiamenti G2B-44C:

- `LOCAL_SERVICE_INSTANCE_ID = None` (nessun pin inventato)
- Niente default su Service ID
- `resolve_ssh_user()` richiede `G2B44_SSH_USER`
- Rifiuta esplicitamente Service ID / deployment ID / runtime instance ID
- Se manca o è sbagliato → `STOP` rc **13**, **nessun** SSH avviato
- Arming remoto effettivo = `G2B44_DIRECT_SSH=1` **e** SI id Founder valido

Comando (solo quando SI id fornito):

```bash
ssh -N … -L 127.0.0.1:27118:127.0.0.1:27017 \
  <SERVICE_INSTANCE_ID>@ssh.railway.com
```

---

## 5. Test offline

Suite aggiornata: `_g2b44_offline_suite.py`  
**PASSED 12 / FAILED 0**

In particolare:

- T01: argv con SI fittizio ok; **Service ID rifiutato** da `build_ssh_argv`
- T06: missing / service-id / deployment / runtime → fail; UUID non-forbidden → ok
- T07: non armato → 90; armato senza SI → **13** + `SSH_SERVICE_INSTANCE_ID_REQUIRED`

---

## 6. Stato verso G2B-44R

| Voce | Stato |
|------|--------|
| Script corretto | sì |
| Test offline | 12/12 |
| Service Instance ID | **mancante — Founder** |
| Autorizzazione remota | **non** raccomandata finché manca `G2B44_SSH_USER` |

Testo minimo per sbloccare G2B-44R (dopo che Founder copia l’SI id):

```
G2B44_DIRECT_SSH=1
G2B44_EXPECTED_SHA=5e45d143e7d56c0511566dea08efde63a82a1c7364ec495290e83627c04d337a
G2B44_SSH_USER=<SERVICE_INSTANCE_ID_FROM_DASHBOARD>
G2B44_HOLD_S=12
python3 .tmp-v4-build/_g2b44_direct_ssh_once.py
```

---

## 7. STOP

- Correzione identity completata.  
- Nessuna esecuzione remota.  
- Nessun nuovo audit ampio.  
- Prossimo passo Founder: **fornire Service Instance ID** da dashboard, poi auth G2B-44R.
