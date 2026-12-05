import React, { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import AgencyShell from "./components/AgencyShell";
import InviteMemberModal from "./components/InviteMemberModal";
import { api } from "../../shared/lib/api";
import { useAuth } from "../../shared/lib/auth";

export default function MembersPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [tab, setTab] = useState("members");
  const [members, setMembers] = useState([]);
  const [invites, setInvites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [toast, setToast] = useState("");
  const [removingId, setRemovingId] = useState(null);
  const [confirmRemove, setConfirmRemove] = useState(null); // member object
  const [seats, setSeats] = useState(null);

  const canInvite =
    user?.role === "agency_admin" ||
    user?.role === "super_admin" ||
    user?.role === "group_admin";
  const canManage = canInvite;
  const ROLE_OPTIONS = ["agency_admin", "branch_admin", "agent", "branch_agent"];

  const load = async () => {
    setLoading(true);
    try {
      const [m, i, j] = await Promise.all([
        api.get("/app/agencies/me/members").catch(() => ({ data: [] })),
        canInvite
          ? api.get("/app/agencies/me/invites").catch(() => ({ data: [] }))
          : Promise.resolve({ data: [] }),
        api.get("/app/setup-journey").catch(() => ({ data: null })),
      ]);
      setMembers(m.data || []);
      setInvites(i.data || []);
      setSeats(j.data?.context?.team || null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onInvited = (invite) => {
    setToast(t("members.invite_sent", { email: invite.email }));
    load();
    setTimeout(() => setToast(""), 3500);
  };

  const revoke = async (id) => {
    try {
      await api.delete(`/app/agencies/me/invites/${id}`);
      load();
    } catch {
      // ignore
    }
  };

  const detailMsg = (e, map) => {
    const d = e?.response?.data?.detail;
    if (e?.response?.status === 403) {
      return map[d] || "Operazione non autorizzata (403)";
    }
    return map[d] || (typeof d === "string" ? d : "Operazione non riuscita");
  };

  const removeMember = async (member) => {
    if (!member?.id || removingId) return;
    setRemovingId(member.id);
    try {
      await api.delete(`/app/agencies/me/members/${member.id}`);
      setToast(`Rimosso ${member.email || member.name} dall'agenzia`);
      setConfirmRemove(null);
      await load();
      setTimeout(() => setToast(""), 3500);
    } catch (e) {
      const map = {
        self_remove_forbidden: "Non puoi rimuovere te stesso",
        last_owner_forbidden: "Non puoi rimuovere l'ultimo amministratore",
        owner_remove_forbidden: "Non puoi rimuovere il titolare dell'agenzia",
        member_not_found: "Membro non trovato",
      };
      setToast(detailMsg(e, map));
      setTimeout(() => setToast(""), 4000);
    } finally {
      setRemovingId(null);
    }
  };

  const changeRole = async (member, role) => {
    if (!member?.id || !role || role === member.role) return;
    try {
      await api.patch(`/app/agencies/me/members/${member.id}/role`, {
        role,
        reason: "admin_ui_role_change",
      });
      setToast(`Ruolo aggiornato: ${member.email || member.name} → ${role}`);
      await load();
      setTimeout(() => setToast(""), 3500);
    } catch (e) {
      const map = {
        owner_role_locked: "Ruolo del titolare bloccato",
        last_owner_forbidden: "Non puoi declassare l'ultimo amministratore",
        self_demote_forbidden: "Non puoi declassare te stesso",
        active_membership_not_found: "Membership attiva non trovata",
        invalid_role: "Ruolo non valido",
        member_not_found: "Membro non trovato",
        forbidden: "Permesso negato",
      };
      setToast(detailMsg(e, map));
      setTimeout(() => setToast(""), 4000);
    }
  };

  const suspendMember = async (member) => {
    if (!member?.id) return;
    try {
      await api.post(`/app/agencies/me/members/${member.id}/suspend`);
      setToast(`Sospeso ${member.email || member.name}`);
      await load();
      setTimeout(() => setToast(""), 3500);
    } catch (e) {
      const map = {
        self_suspend_forbidden: "Non puoi sospendere te stesso",
        owner_suspend_forbidden: "Non puoi sospendere il titolare",
        active_membership_not_found: "Membership attiva non trovata",
        member_not_found: "Membro non trovato",
      };
      setToast(detailMsg(e, map));
      setTimeout(() => setToast(""), 4000);
    }
  };

  const unsuspendMember = async (member) => {
    if (!member?.id) return;
    try {
      await api.post(`/app/agencies/me/members/${member.id}/unsuspend`);
      setToast(`Riattivato ${member.email || member.name}`);
      await load();
      setTimeout(() => setToast(""), 3500);
    } catch (e) {
      const map = {
        suspended_membership_not_found: "Nessuna membership sospesa",
        member_not_found: "Membro non trovato",
      };
      setToast(detailMsg(e, map));
      setTimeout(() => setToast(""), 4000);
    }
  };

  return (
    <AgencyShell current="members">
      <section data-testid="members-page" className="space-y-6">
        <div className="flex items-end justify-between flex-wrap gap-4">
          <div>
            <h1
              className="text-3xl md:text-4xl tracking-tight"
              style={{ fontFamily: "'Fraunces', Georgia, serif" }}
            >
              {t("members.title")}
            </h1>
            <p className="text-stone-600 mt-1">{t("members.subtitle")}</p>
            {seats ? (
              <p className="mt-2 text-xs font-sans text-stone-500" data-testid="members-seats">
                Posti piano {seats.tier || "—"}: {seats.members}
                {seats.max_agents < 0 ? " / illimitati" : ` / ${seats.max_agents}`}
                {seats.pending_invites ? ` · ${seats.pending_invites} invite pending` : ""}
                {seats.seats_left != null ? ` · liberi ${seats.seats_left}` : ""}
                {" · "}Attiva colleghi con «Invita» (magic-link email).
              </p>
            ) : null}
          </div>
          {canInvite && (
            <button
              data-testid="open-invite-modal"
              onClick={() => setModalOpen(true)}
              disabled={seats?.seats_left === 0}
              className="px-5 py-2.5 bg-stone-900 text-stone-50 text-xs uppercase tracking-widest font-medium rounded-md hover:bg-stone-700 transition disabled:opacity-40"
            >
              + {t("members.invite_btn")}
            </button>
          )}
        </div>

        {/* Tabs */}
        <div className="flex border-b border-stone-200" role="tablist">
          <TabBtn active={tab === "members"} onClick={() => setTab("members")} testid="tab-members">
            {t("members.tab_members")} ({members.length})
          </TabBtn>
          {canInvite && (
            <TabBtn active={tab === "invites"} onClick={() => setTab("invites")} testid="tab-invites">
              {t("members.tab_invites")} ({invites.filter((x) => x.status === "pending").length})
            </TabBtn>
          )}
        </div>

        {/* Toast */}
        {toast && (
          <p data-testid="invite-toast" className="text-sm text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-md px-4 py-2">
            ✓ {toast}
          </p>
        )}

        {/* MEMBERS LIST */}
        {tab === "members" && (
          <div data-testid="members-list" className="bg-white border border-stone-200 rounded-lg overflow-hidden">
            {loading ? (
              <p className="p-6 text-sm text-stone-500">{t("common.loading")}</p>
            ) : members.length === 0 ? (
              <p className="p-6 text-sm text-stone-500">{t("members.no_members")}</p>
            ) : (
              <table className="w-full text-sm">
                <thead className="bg-stone-50 border-b border-stone-200">
                  <tr className="text-left text-xs uppercase tracking-widest text-stone-500">
                    <th className="px-4 py-3 font-medium">{t("members.table_name")}</th>
                    <th className="px-4 py-3 font-medium">{t("members.table_email")}</th>
                    <th className="px-4 py-3 font-medium">{t("members.table_role")}</th>
                    <th className="px-4 py-3 font-medium">{t("members.table_status")}</th>
                    {canManage && (
                      <th className="px-4 py-3 font-medium text-right">{t("members.table_actions")}</th>
                    )}
                  </tr>
                </thead>
                <tbody>
                  {members.map((m) => (
                    <tr key={m.id} className="border-b border-stone-100 last:border-0" data-testid={`member-row-${m.id}`}>
                      <td className="px-4 py-3 font-medium text-stone-900">{m.name}</td>
                      <td className="px-4 py-3 text-stone-600">{m.email}</td>
                      <td className="px-4 py-3">
                        {canManage && m.id !== user?.id ? (
                          <select
                            data-testid={`member-role-${m.id}`}
                            className="text-xs uppercase tracking-widest border border-stone-200 rounded px-2 py-1 bg-white"
                            value={m.role || "agent"}
                            onChange={(e) => changeRole(m, e.target.value)}
                          >
                            {ROLE_OPTIONS.map((r) => (
                              <option key={r} value={r}>
                                {r}
                              </option>
                            ))}
                            {!ROLE_OPTIONS.includes(m.role) && m.role ? (
                              <option value={m.role}>{m.role}</option>
                            ) : null}
                          </select>
                        ) : (
                          <span className="inline-block px-2 py-0.5 text-xs uppercase tracking-widest rounded bg-stone-100 text-stone-700">
                            {m.role}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-block px-2 py-0.5 text-xs uppercase tracking-widest rounded ${
                            m.is_active
                              ? "bg-emerald-50 text-emerald-700"
                              : "bg-amber-50 text-amber-800"
                          }`}
                        >
                          {m.is_active ? t("members.status_active") : "sospeso"}
                        </span>
                      </td>
                      {canManage && (
                        <td className="px-4 py-3 text-right space-x-3">
                          {m.id !== user?.id && (
                            <>
                              {m.is_active ? (
                                <button
                                  type="button"
                                  data-testid={`suspend-member-${m.id}`}
                                  onClick={() => suspendMember(m)}
                                  className="text-xs uppercase tracking-widest text-amber-800 hover:text-amber-950"
                                >
                                  Sospendi
                                </button>
                              ) : (
                                <button
                                  type="button"
                                  data-testid={`unsuspend-member-${m.id}`}
                                  onClick={() => unsuspendMember(m)}
                                  className="text-xs uppercase tracking-widest text-emerald-800 hover:text-emerald-950"
                                >
                                  Riattiva
                                </button>
                              )}
                              <button
                                type="button"
                                data-testid={`remove-member-${m.id}`}
                                onClick={() => setConfirmRemove(m)}
                                className="text-xs uppercase tracking-widest text-red-700 hover:text-red-900"
                              >
                                Rimuovi
                              </button>
                            </>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}

        {/* INVITES LIST */}
        {tab === "invites" && (
          <div data-testid="invites-list" className="bg-white border border-stone-200 rounded-lg overflow-hidden">
            {loading ? (
              <p className="p-6 text-sm text-stone-500">{t("common.loading")}</p>
            ) : invites.length === 0 ? (
              <p className="p-6 text-sm text-stone-500">{t("members.no_invites")}</p>
            ) : (
              <table className="w-full text-sm">
                <thead className="bg-stone-50 border-b border-stone-200">
                  <tr className="text-left text-xs uppercase tracking-widest text-stone-500">
                    <th className="px-4 py-3 font-medium">{t("members.table_email")}</th>
                    <th className="px-4 py-3 font-medium">{t("members.table_role")}</th>
                    <th className="px-4 py-3 font-medium">{t("members.table_status")}</th>
                    <th className="px-4 py-3 font-medium text-right">{t("members.table_actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {invites.map((inv) => (
                    <tr key={inv.id} className="border-b border-stone-100 last:border-0" data-testid={`invite-row-${inv.id}`}>
                      <td className="px-4 py-3 font-medium text-stone-900">{inv.email}</td>
                      <td className="px-4 py-3 text-stone-600 uppercase text-xs tracking-widest">{inv.role}</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={inv.status} t={t} />
                      </td>
                      <td className="px-4 py-3 text-right">
                        {inv.status === "pending" && (
                          <button
                            data-testid={`revoke-invite-${inv.id}`}
                            onClick={() => revoke(inv.id)}
                            className="text-xs uppercase tracking-widest text-red-700 hover:text-red-900"
                          >
                            {t("members.revoke")}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </section>

      <InviteMemberModal open={modalOpen} onClose={() => setModalOpen(false)} onInvited={onInvited} />

      {confirmRemove && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          data-testid="remove-member-dialog"
          role="dialog"
          aria-modal="true"
        >
          <div className="max-w-md w-full bg-white border border-stone-200 p-6 space-y-4">
            <h2 className="text-lg text-stone-900" style={{ fontFamily: "'Fraunces', Georgia, serif" }}>
              Rimuovere dal team?
            </h2>
            <p className="text-sm text-stone-600">
              <strong>{confirmRemove.name || confirmRemove.email}</strong> perderà l&apos;accesso
              all&apos;agenzia. L&apos;account utente non viene eliminato.
            </p>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmRemove(null)}
                className="px-4 py-2 text-xs uppercase tracking-widest border border-stone-300"
              >
                Annulla
              </button>
              <button
                type="button"
                data-testid="confirm-remove-member"
                disabled={!!removingId}
                onClick={() => removeMember(confirmRemove)}
                className="px-4 py-2 text-xs uppercase tracking-widest bg-red-700 text-white disabled:bg-stone-300"
              >
                {removingId ? "…" : "Conferma rimozione"}
              </button>
            </div>
          </div>
        </div>
      )}
    </AgencyShell>
  );
}

function TabBtn({ active, onClick, testid, children }) {
  return (
    <button
      onClick={onClick}
      data-testid={testid}
      className={`px-4 py-2.5 text-xs uppercase tracking-widest font-medium transition border-b-2 -mb-px ${
        active
          ? "border-stone-900 text-stone-900"
          : "border-transparent text-stone-500 hover:text-stone-900"
      }`}
    >
      {children}
    </button>
  );
}

function StatusBadge({ status, t }) {
  const map = {
    pending: { txt: t("members.status_pending"), cls: "bg-amber-50 text-amber-700" },
    accepted: { txt: t("members.status_accepted"), cls: "bg-emerald-50 text-emerald-700" },
    revoked: { txt: t("members.status_revoked"), cls: "bg-stone-100 text-stone-500" },
    expired: { txt: t("members.status_expired"), cls: "bg-red-50 text-red-700" },
  };
  const cfg = map[status] || map.pending;
  return (
    <span className={`inline-block px-2 py-0.5 text-xs uppercase tracking-widest rounded ${cfg.cls}`}>
      {cfg.txt}
    </span>
  );
}
