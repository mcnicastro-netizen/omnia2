/**
 * Resolve invite token from URL search/hash.
 * Query (?token=) wins — new emails (INVITE-05). Hash kept for legacy emails (L5).
 * Never log the returned value.
 */
export function resolveAcceptInviteToken({ search = "", hash = "" } = {}) {
  const rawSearch = String(search || "");
  const q = new URLSearchParams(
    rawSearch.startsWith("?") ? rawSearch.slice(1) : rawSearch
  ).get("token");
  const h = new URLSearchParams(String(hash || "").replace(/^#/, "")).get("token");
  const token = (q || h || "").trim();
  return token || null;
}

/** Map verify API detail → i18n key under accept_invite.* */
export function acceptInviteErrorKey(detail, { missingToken = false } = {}) {
  if (missingToken || detail === "missing_token") return "missing_token";
  if (detail === "invite_expired") return "expired";
  if (detail === "invite_used_or_revoked") return "used";
  if (detail === "invite_invalid") return "invalid";
  return "invalid";
}
