/**
 * GTM-06C — selezione esplicita fonte crediti (organization | user).
 * Allineato al contratto staging_api: nessun blend, nessun fallback silenzioso.
 */

export function orgSpendable(credits) {
  if (!credits) return 0;
  const v = credits.spendable ?? credits.balance;
  return Math.max(0, Number(v) || 0);
}

export function userSpendable(credits) {
  if (!credits) return 0;
  return Math.max(0, Number(credits.user_spendable) || 0);
}

export function requiredCredits(credits, fallback = 1) {
  if (!credits) return fallback;
  return Math.max(1, Number(credits.required) || fallback);
}

/** True quando entrambe le fonti bastano per il required. */
export function bothSourcesSufficient(credits) {
  const req = requiredCredits(credits);
  return orgSpendable(credits) >= req && userSpendable(credits) >= req;
}

/**
 * Decide se mostrare il selettore e quale source inviare.
 * @returns {{
 *   needsExplicitChoice: boolean,
 *   autoSource: 'organization'|'user'|null,
 *   canGenerateWithoutChoice: boolean,
 *   blockingReason: string|null
 * }}
 */
export function analyzeCreditSources(credits) {
  if (!credits) {
    return {
      needsExplicitChoice: false,
      autoSource: null,
      canGenerateWithoutChoice: true,
      blockingReason: null,
    };
  }
  const req = requiredCredits(credits);
  const orgOk = orgSpendable(credits) >= req;
  const userOk = userSpendable(credits) >= req;
  if (orgOk && userOk) {
    return {
      needsExplicitChoice: true,
      autoSource: null,
      canGenerateWithoutChoice: false,
      blockingReason: null,
    };
  }
  if (orgOk) {
    return {
      needsExplicitChoice: false,
      autoSource: "organization",
      canGenerateWithoutChoice: true,
      blockingReason: null,
    };
  }
  if (userOk) {
    return {
      needsExplicitChoice: false,
      autoSource: "user",
      canGenerateWithoutChoice: true,
      blockingReason: null,
    };
  }
  return {
    needsExplicitChoice: false,
    autoSource: null,
    canGenerateWithoutChoice: false,
    blockingReason: "insufficient",
  };
}

/**
 * Risolve credit_source da inviare al backend.
 * @param {object|null} credits
 * @param {'organization'|'user'|''|null} selected
 * @returns {{ ok: true, credit_source: string|undefined } | { ok: false, error: string }}
 */
export function resolveCreditSourceForGenerate(credits, selected) {
  const analysis = analyzeCreditSources(credits);
  if (analysis.blockingReason === "insufficient") {
    return {
      ok: false,
      error: formatInsufficientMessage(credits),
    };
  }
  if (analysis.needsExplicitChoice) {
    const s = (selected || "").trim();
    if (s !== "organization" && s !== "user") {
      return {
        ok: false,
        error:
          "Sono disponibili crediti filiale e crediti personali. Seleziona la fonte da addebitare.",
      };
    }
    const req = requiredCredits(credits);
    if (s === "organization" && orgSpendable(credits) < req) {
      return {
        ok: false,
        error: `Crediti filiale insufficienti: servono ${req}, disponibili ${orgSpendable(credits)}.`,
      };
    }
    if (s === "user" && userSpendable(credits) < req) {
      return {
        ok: false,
        error: `Crediti personali insufficienti: servono ${req}, disponibili ${userSpendable(credits)}.`,
      };
    }
    return { ok: true, credit_source: s };
  }
  // Una sola fonte: non inviare se backend può auto-risolvere; inviamo comunque
  // la fonte univoca per tracciabilità (nessun fallback cross-source).
  if (analysis.autoSource) {
    return { ok: true, credit_source: analysis.autoSource };
  }
  return { ok: true, credit_source: undefined };
}

export function formatInsufficientMessage(credits) {
  if (!credits) return "Crediti insufficienti.";
  const req = requiredCredits(credits);
  const org = orgSpendable(credits);
  const user = userSpendable(credits);
  const unalloc = Math.max(0, Number(credits.unallocated) || 0);
  if (credits.needs_allocation || (org < req && user < req && unalloc > 0)) {
    return (
      `Crediti presenti sul wallet centrale (${unalloc}) ma non allocati. ` +
      `Spendibili filiale ${org}, personali ${user}, richiesti ${req}. ` +
      `Il Main Admin deve assegnarli da Impostazioni → Billing → Wallet.`
    );
  }
  return `Crediti insufficienti: servono ${req}, filiale ${org}, personali ${user}.`;
}

export function formatApiCreditError(detail) {
  if (!detail) return "Operazione crediti non riuscita.";
  if (typeof detail === "string") return detail;
  if (detail.error === "credit_source_required") {
    return (
      detail.message ||
      "Seleziona la fonte crediti (filiale o personale) prima di generare."
    );
  }
  if (detail.error === "credits_unallocated") {
    return detail.message || formatInsufficientMessage(detail);
  }
  if (detail.error === "insufficient_credits") {
    return detail.message || formatInsufficientMessage(detail);
  }
  return detail.message || detail.error || "Errore crediti.";
}

/** Costruisce il campo credit_source sul payload generate (senza mutare altri campi). */
export function attachCreditSource(payload, credits, selected) {
  const resolved = resolveCreditSourceForGenerate(credits, selected);
  if (!resolved.ok) {
    return { ok: false, error: resolved.error, payload: null };
  }
  const next = { ...payload };
  if (resolved.credit_source) {
    next.credit_source = resolved.credit_source;
  }
  return { ok: true, error: null, payload: next };
}
