# REPORT — G2B-45B SSH Key Verification (nuova chiave)

Data: 2026-12-05  
Mandato: verifica **locale** post-ricreazione chiave · preparazione G2B-44R2 · **nessun** remoto  
Vincoli: no SSH remoto, no Railway remoto, no mongosh, no MongoDB Production

## Esito

**LOCAL_READY — NON PASS PIENO**

Motivo del non-PASS pieno (criterio 3 del mandato):

> La corrispondenza tra la pubblica locale e quella **effettivamente registrata su Railway** **non** è dimostrabile dalle sole evidenze locali.

```
CHIAVE_LOCALE: PASS (presente, derivabile senza passphrase, fingerprint stabile)
SCRIPT_ARGV_-i_IdentitiesOnly: PASS
SCRIPT_SHA: PASS (match candidato)
VINCOLI_G2B-44: PASS (no connect, retry=0, SI obbligatorio, Service ID forbidden)
REGISTRAZIONE_RAILWAY: NON DIMOSTRABILE IN LOCALE
DATO_MANCANTE: conferma Founder/dashboard che la chiave workspace mostra
  fingerprint SHA256:MoJoO2GD4wni7mg7fGUAxDPHpYpzX4Ya2pxjmwZqjq4
  (o lo stesso blob pubblico sotto)
```

---

## 1. Coppia chiavi

| Voce | Valore |
|------|--------|
| Privata | `/home/omnia/.ssh/omnia_railway_ed25519` (mode 600) |
| Pubblica | `/home/omnia/.ssh/omnia_railway_ed25519.pub` (mode 644) |
| Commento | `omnia-railway-wsl` |
| Passphrase | assente (`ssh-keygen -y -P ''` → OK) |
| Privata→pubblica | match blob |
| Presentabile (gate script) | `SSH_KEY_PRESENTABLE_FILE` |

Fingerprint SHA256 pubblica:

`SHA256:MoJoO2GD4wni7mg7fGUAxDPHpYpzX4Ya2pxjmwZqjq4`

Blob pubblico:

`AAAAC3NzaC1lZDI1NTE5AAAAILdr4mTNSfGB9s96WqLrNjIzFIIWgd+tBaENzLZQEasb`

Nessuna chiave privata esposta.

---

## 2. Script candidato

| Voce | Valore |
|------|--------|
| Path | `.tmp-v4-build/_g2b44_direct_ssh_once.py` |
| SHA atteso | `cd16612df4ed0ed8866e60d1330d2d3a3094c61533ef2a688c107e712eece273` |
| SHA letto | `cd16612df4ed0ed8866e60d1330d2d3a3094c61533ef2a688c107e712eece273` |
| Match | **SÌ** |

Comando OpenSSH effettivo (forma):

- `-i /home/omnia/.ssh/omnia_railway_ed25519` (assoluto)
- `-o IdentitiesOnly=yes`
- `-o BatchMode=yes`
- `-N`, `-L 127.0.0.1:27118:127.0.0.1:27017`
- pin fingerprint/blob = quelli sopra
- `verify_ssh_key_material()` ok su questa chiave

---

## 3. Vincoli G2B-44 / 44C

| Vincolo | Stato |
|---------|--------|
| No `railway connect` nel tunnel | sì |
| `retry: false`, attempts=1 | sì |
| SSH user = SI id da env (non Service ID) | sì |
| Service ID / deployment / runtime rifiutati | sì |
| Un solo mongosh `quit(0)` | sì |
| Cleanup + porta libera | sì (codice) |

---

## 4. Registrazione Railway (criterio 3)

Ricerca locale in `.tmp-v4-build` di evidenze che la dashboard abbia accettato questa pubblica: **nessuna prova indipendente** (solo pin nello script / artefatti locali di creazione).

Dichiarazione verbale Founder («chiave nuova aggiunta») **non** equivale a evidenza tecnica locale della fingerprint in dashboard.

**Dato mancante (uno solo):**  
screenshot o lettura dashboard workspace SSH keys che mostri  
`SHA256:MoJoO2GD4wni7mg7fGUAxDPHpYpzX4Ya2pxjmwZqjq4`  
oppure la riga pubblica completa `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILdr4mTNSfGB9s96WqLrNjIzFIIWgd+tBaENzLZQEasb omnia-railway-wsl`.

---

## 5. Test offline

Suite `_g2b44_offline_suite.py`: **PASSED 13 / FAILED 0**  
T13: `presentable=True` / `SSH_KEY_PRESENTABLE_FILE`

---

## 6. Impatto su G2B-44R2

- Lato **macchina/script**: pronto (SHA `cd16612d…`, chiave presentabile).  
- Lato **autorizzazione remota**: ammissibile solo se Founder conferma il dato mancante §4 (o lo allega).  
- Senza quella conferma, G2B-45B resta **non PASS pieno** per mandato.

---

## 7. STOP

Nessuna connessione remota eseguita. Nessun mongosh. Nessuna modifica Production.
