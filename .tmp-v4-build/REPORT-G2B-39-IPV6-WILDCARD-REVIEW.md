# REPORT — G2B-39 Review mirata IPv6 wildcard `::`

Data: 2026-12-05  
Mandato: review Founder mirata · **sola lettura** · **nessuna** modifica · **nessuna** Production/Railway/mongosh  
Domanda: il codice può autorizzare mongosh verso `127.0.0.1` quando `ss` mostra soltanto `::`, senza dimostrare dual-stack?

## Verdetto

**Compatibilità IPv4 con listener `::` — NON DIMOSTRABILE dal codice attuale.**

Il gate **autorizza** comunque (imposta `ipv4_loopback_compatible=True` per ipotesi).  
Risposta alla domanda di accettazione: **Sì, oggi il codice può autorizzare mongosh in quel caso — ma senza prova dual-stack.** Questo è un **falso positivo di compatibilità**, non una dimostrazione.

---

## 1. File e funzioni interessati

| File | Funzione / punto | Ruolo |
|------|------------------|--------|
| `_g2b22_acquire_once.py` | `parse_ss_local_address` L178–244 | classifica bind da riga `ss` |
| `_g2b22_acquire_once.py` | ramo `host in ("::",)` L224–229 | **assume** dual-stack |
| `_g2b22_acquire_once.py` | `pre_mongosh_tunnel_gate` L580–591 | usa `ipv4_loopback_compatible` fail-closed |
| `_g2b38_e2e_offline_suite.py` | `test_af_matrix` · caso `"::": True` | **codifica la stessa ipotesi** nei test |
| `_g2b38_fake_tunnel_helpers.py` | `spawn_ipv6_only_listener` | solo `::1` + `IPV6_V6ONLY=1` — **non** testa `::` |

---

## 2. Comportamento attuale (fatti dal codice)

```224:229:.tmp-v4-build/_g2b22_acquire_once.py
    elif host in ("::",):
        # Dual-stack wildcard — often accepts IPv4-mapped; treat as compatible
        # but record family ipv6_wildcard. Policy: accept (common ss form for *).
        result["address_family"] = "ipv6_wildcard"
        result["ipv4_loopback_compatible"] = True
        result["address_reason"] = "ipv6_wildcard_assumed_dualstack"
```

**Fatto:** `address_reason` contiene la parola `assumed`.  
**Fatto:** `ipv4_loopback_compatible` è forzato a `True`.  
**Fatto:** il gate, se `True`, **non** emette `TUNNEL_LISTENER_AF_MISMATCH` né `TUNNEL_LISTENER_AF_UNVERIFIABLE` per AF; passa al check ownership e può consentire mongosh.

```580:591:.tmp-v4-build/_g2b22_acquire_once.py
    if insp.get("address_parse_ok") is False or insp.get("ipv4_loopback_compatible") is False:
        return {..., "reason": "TUNNEL_LISTENER_AF_MISMATCH"}
    if insp.get("ipv4_loopback_compatible") is None:
        return {..., "reason": "TUNNEL_LISTENER_AF_UNVERIFIABLE"}
```

**Fatto:** `ss` fornisce al più local address / porta / pid; **non** legge `IPV6_V6ONLY`.  
**Fatto:** `/proc` usato dal gate è per identità processo (pid/ppid/starttime), **non** per opzioni socket.  
**Fatto:** nessun altro ramo interroga `getsockopt(IPV6_V6ONLY)` o equivalente non-TCP.

Suite: `test_af_matrix` aspetta `"::": True` — allinea i test all’ipotesi, non la confuta.

---

## 3. Rischio tecnico di `::`

| Concetto | Significato | Distinzione |
|----------|-------------|-------------|
| Wildcard IPv6 `::` | bind “qualsiasi” in famiglia IPv6 (in `ss` spesso `:::PORT`) | **non** implica da solo IPv4 |
| Dual-stack | stesso socket accetta anche IPv4-mapped (tipicamente `IPV6_V6ONLY=0`) | **proprietà di configurazione**, non dell’indirizzo stampato |
| Compatibilità URI `127.0.0.1` | mongosh apre TCP **IPv4** loopback | richiede accept IPv4 reale sul listener |

Un socket bound a `::` con **`IPV6_V6ONLY=1`** resta IPv6-only: `ss` può comunque mostrare `:::PORT`, mentre `connect(127.0.0.1:PORT)` fallisce (ECONNREFUSED / unreachable).  
Trattare `::` come “sicuramente compatibile” confonde **wildcard** con **dual-stack dimostrato**.

---

## 4. Compatibilità dimostrabile o no?

| Affermazione | Stato |
|--------------|--------|
| Il codice *classifica* `::` come compatibile | **FATTO** |
| Tale classificazione si basa su prova dual-stack da `ss`/`/proc` | **FALSO** — è un’assunzione esplicita |
| Esiste nel percorso gate una lettura di `IPV6_V6ONLY` | **NO** (verificato: assente) |
| Una probe TCP dimostrerebbe dual-stack | sì in teoria, ma **vietata** dalla policy no-probe / mongosh=primo client |
| Quindi la compatibilità è dimostrabile con i soli strumenti ammessi oggi | **NON DIMOSTRABILE** |

**Ipotesi (non usata come prova):** su molti Linux default `IPV6_V6ONLY=0` per `::` — frequente, **non** garantita, non letta dal codice.

---

## 5. Correzione minima raccomandata (**non implementata**)

In `parse_ss_local_address`, ramo `host in ("::",)`:

- impostare `ipv4_loopback_compatible = None` (o rimuovere il `True`);
- `address_reason = "ipv6_wildcard_dualstack_unproven"` (o equivalente);
- lasciare che `pre_mongosh_tunnel_gate` emetta **`TUNNEL_LISTENER_AF_UNVERIFIABLE`** e **non** avvii mongosh.

Alternativa più aggressiva (`False` → `AF_MISMATCH`) è possibile ma meno precisa: il problema non è “certo mismatch”, è “**non verificabile** senza probe”.

Non reintrodurre probe TCP per “dimostrare” dual-stack.

---

## 6. Test offline minimo

Un solo caso aggiuntivo (o correzione del caso esistente in `test_af_matrix`):

1. Input: riga `ss` fissa `LISTEN … :::27118 …` (host parse = `::`).
2. Atteso: `ipv4_loopback_compatible is None` (o non `True`).
3. Gate con owner altrimenti valido → reason **`TUNNEL_LISTENER_AF_UNVERIFIABLE`**, mongosh non avviato.
4. Aggiornare `"::": True` → fail-closed in `test_af_matrix` (oggi **rinforza** l’ipotesi errata).

Opzionale (fuori da questo mini-fix se non autorizzato): mock listener `bind("::")` + `IPV6_V6ONLY=1` solo per documentare il rischio OS — non necessario per accettare il fail-closed sul parse.

---

## 7. File da modificare in una futura auth locale

| File | Perché |
|------|--------|
| `_g2b22_acquire_once.py` | unico punto decisionale `::` |
| `_g2b38_e2e_offline_suite.py` | allineare `test_af_matrix` / assert UNVERIFIABLE |

`_g2b38_fake_tunnel_helpers.py`: **non** obbligatorio per la correzione minima (parse/gate).

---

## 8. SHA-256 file esaminati

| File | SHA-256 |
|------|---------|
| `_g2b22_acquire_once.py` | `a93257b52cd293b0be22b5b6cd5dd0c1192a1e404028cdd8af362ee70237cd0f` |
| `_g2b38_e2e_offline_suite.py` | `c78a92cc4025856a65b01721b1e377c3b1f4072042023a869fc1d63fbf844edf` |
| `_g2b38_fake_tunnel_helpers.py` | `41cc36e052d5606d2b788ccf66dfcf06e23941c1f25d842f91629f515626b557` |

Nessun file modificato in questa review.

---

## Risposta univoca

> Il codice può autorizzare mongosh verso `127.0.0.1` quando `ss` mostra soltanto `::`, senza dimostrare che il socket sia dual-stack?

**Sì, può autorizzarlo — ed è un errore di policy rispetto al fail-closed AF.**  
La compatibilità **non** è dimostrata; è **assunta** (`ipv6_wildcard_assumed_dualstack`).  
Raccomandazione: trattare `::` come **`TUNNEL_LISTENER_AF_UNVERIFIABLE`** finché non esiste prova non-TCP ammessa (oggi non c’è).

**STOP.** Nessuna implementazione. Attendere Founder.
