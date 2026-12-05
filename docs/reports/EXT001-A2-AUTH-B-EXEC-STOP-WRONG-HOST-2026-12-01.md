# EXT-001 A2 — Auth B esecuzione **STOP** (host errato)

**Data:** 2026-12-01 Europe/Rome  
**Auth B legale:** **concessa** (Founder · §9 @ `4f5945e`)  
**Esecuzione:** **NON AVVIATA**  

---

## Motivo STOP (inderogabile)

Il mandato Auth B e la precauzione Founder richiedono esecuzione **esclusiva** su:

- PC Windows 10 Home del Founder  
- Toshiba `D:` + container `D:\OMNIA-DR\omnia-ext001.hc` → `V:`

Questo agent gira su **Cursor Cloud Linux** (`uname` = Linux · `veracrypt` assente · `D:` assente).

Quindi:

| Controllo | Evidenza | Esito |
|-----------|----------|-------|
| PC Founder Windows | Linux Cloud VM | **FAIL** → STOP |
| Container / mount `V:` | Non raggiungibile | **FAIL** → STOP |
| Dump su `V:\` | Impossibile senza host corretto | **non tentato** |
| Tunnel / mongodump | Non aperti | **non tentati** |

Aprire un tunnel e salvare l’archive fuori da `V:` violerebbe il §9.  
Non è stato fatto alcun dump, né tentativo di aggiramento.

---

## Stato auth

| Voce | Stato |
|------|-------|
| Auth A | **PASS** (invariato) |
| Auth B (firma) | **AUTORIZZATA** |
| Auth B (esecuzione) | **STOP — wrong host** |
| Auth C | non avviata |

---

## Cosa fare (Founder)

1. Eseguire Auth B **sul PC Windows** (Cursor Desktop / agent locale su quella macchina, o esecuzione manuale del runbook).  
2. Oppure confermare un percorso diverso **solo** con nuova auth esplicita (non questo STOP).  

L’archivio non esiste ancora. Niente da cancellare. Niente da ripetere su Auth A.
