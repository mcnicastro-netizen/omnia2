# PAM — correzione venue dogfooding (nota storica)

**Data nota:** 22-Dic-2026
**Decisione:** D-F10 APPROVATA
**File SoT:** `memory/PRODUCT_ACCEPTANCE_MATRIX.md`
**Stato attuale:** correzione **già applicata**. Questo file non è più un delta in attesa.

D-F10 non è “Push SoT”. Push, commit e migrazione in `memory/DECISIONS.md` restano attività separate, non eseguite.

---

## Cosa è stato corretto nella PAM SoT

- Venue dogfooding = **Staging**, non Production.
- Dogfood di schermate e funzioni ≠ completamento e certificazione dell’intero journey operativo di un’agenzia.
- **Production** resta esplicitamente in **HOLD**.
- Journey J1–J9: certificazione ancora ⬜. Done PAM resta S∧C∧R∧A∧F.

Verifica di lettura in questo passaggio: la PAM SoT riporta Staging, Production HOLD, certificazione journey non chiusa.

---

## Testo storico del delta, prima dell’applicazione

Il delta originario proponeva di sostituire i riferimenti a Production con Staging e di non marcare i journey come Done solo perché il giro era stato fatto. Quel testo è stato applicato alla PAM in un passaggio autorizzato successivo.

---

## Cosa non cambia

- Gate S∧C∧R∧A∧F.
- Journey J1–J9 come percorsi.
- Questo passaggio di riconciliazione **non** modifica la PAM.

---

## STOP

`memory/PRODUCT_ACCEPTANCE_MATRIX.md` non modificato in questo passaggio.
