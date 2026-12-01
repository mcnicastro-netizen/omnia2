# Report — Controllo riserve v1.3 → **v1.3.1**

**Data:** 2026-12-01 Europe/Rome  
**Scope:** solo lab locale + docs · **nessun** Railway / Toshiba / Mongo commerciale  

---

## 1. Riserva A — footprint `mongod` per dryRun

| Misura | Valore |
|--------|--------|
| Lab | MongoDB **8.0.38** · Linux agent · dbpath vuoto |
| Size dopo init | **209 796 015 bytes ≈ 201 MB** (`du -sb`) |
| Dopo dryRun | ≈ 201 MB (invariato ordine) |
| Stima runbook v1.3 «≪ 10 MB» | **FALSA — ritirata** |

**Conclusione:** non ospitare `--dbpath` su `V:` (contenitore 512 MB).  
**Alternativa documentata:** L2a SHA obbligatorio; L2b opzionale con dbpath su `%LOCALAPPDATA%\omnia-ext001-dryrun-mongod` (C:, motore vuoto); oppure dryRun tunnel esplicito (Auth A).

## 2. Riserva B — installer MSI

§4.1 aggiornato: ricerca `VeraCrypt*.msi` **e** `*.exe`; priorità SHA256/PGP per MSI; Authenticode se disponibile.

## 3. Test eseguiti

- Avvio `mongod` vuoto porta 27019 · `du` dbpath · dryRun archive sintetico · cleanup  
- Nessun accesso commerciale  

## 4. Verdetto

**A2 PRONTA PER REVISIONE FOUNDER** (v1.3.1).  
**Auth A / Auth B:** non concesse. **Dump:** STOP.

## 5. Commit atteso

Branch `cursor/ciclo2-deep-tenant-isolation-b894` · runbook **v1.3.1**.
