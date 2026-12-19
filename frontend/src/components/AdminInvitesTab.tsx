"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type SendType = "paid_invite" | "free_invite" | "announcement";
type AudienceType = "all_users" | "plan" | "selected_users" | "custom_emails";

const PAID_TEMPLATES = [
  {
    label: "Alumni Discount",
    subject: "Welcome Back · Special Alumni Rate for CyberRange Labs",
    headline: "Continue Your Engineering Path with Strong Fundamentals + Hands-On Labs",
    message:
      "As a returning learner, you qualify for a dedicated discount on your next CyberRange plan. Your promo code is pre-applied below - you can pick a single plan or explore all tiers on /pricing.",
    promoCode: "ALUMNI2000",
    discountType: "fixed" as const,
    discountValue: 500,
  },
  {
    label: "Early Bird Offer",
    subject: "Early Bird Open · Lock In Your CyberRange Plan",
    headline: "Strong Fundamentals + Hands-On Labs at an Early Bird Rate",
    message:
      "Enrollment is open for our upcoming cohort. Use your pre-applied promo code below to reserve your seat before the early bird window closes.",
    promoCode: "EARLY25",
    discountType: "percent" as const,
    discountValue: 25,
  },
  {
    label: "Next Cohort Open",
    subject: "Next Cohort Open · Reserve Your CyberRange Seat",
    headline: "Level Up Your Networking & Security Skills",
    message:
      "Our next guided cohort is now open. Combine strong fundamentals with live hands-on labs and verifiable certificates.",
    promoCode: "",
    discountType: "percent" as const,
    discountValue: 0,
  },
  {
    label: "Live Bootcamp Seat",
    subject: "Seat Available · Live Lab Bootcamp",
    headline: "Join the Live Hands-On Bootcamp",
    message:
      "A seat is ready for you in our upcoming live lab bootcamp. Complete checkout via M-Pesa or Card to confirm your spot.",
    promoCode: "BOOTCAMP15",
    discountType: "percent" as const,
    discountValue: 15,
  },
];

const FREE_TEMPLATES = [
  {
    label: "Cohort Progression",
    subject: "Next Stage Unlocked · Cohort Progression Access",
    headline: "Your Next Lab Track Is Ready",
    message:
      "Congratulations on progressing with the cohort. Use the direct access link below to jump straight into your next set of fundamentals and hands-on labs.",
  },
  {
    label: "VIP / Complimentary",
    subject: "Complimentary Access · Welcome to CyberRange-Africa",
    headline: "Your Complimentary Learner Seat Is Active",
    message:
      "You have been granted direct complimentary access. Click below to open your dashboard and start launching labs immediately.",
  },
  {
    label: "Self-Paced Lab",
    subject: "Direct Access · Self-Paced Lab Track",
    headline: "Start Practicing at Your Own Pace",
    message:
      "Your self-paced lab track is ready. Pair strong fundamentals with guided hands-on lab scenarios anytime.",
  },
  {
    label: "Live Lab Bootcamp",
    subject: "Direct Join Link · Live Lab Bootcamp",
    headline: "You Are Invited to the Live Lab Session",
    message:
      "Use the button below to access your live lab bootcamp workspace ahead of the session.",
  },
  {
    label: "Fresh Access Link",
    subject: "Fresh Access Link · CyberRange-Africa",
    headline: "Here Is Your Fresh Workspace Link",
    message:
      "As requested, here is a fresh direct access link to your CyberRange-Africa learning dashboard.",
  },
];

export default function AdminInvitesTab({ users = [] }: { users?: any[] }) {
  const [sendType, setSendType] = useState<SendType>("paid_invite");
  const [audienceType, setAudienceType] = useState<AudienceType>("all_users");
  const [roleFilter, setRoleFilter] = useState<"student" | "instructor" | "all">("student");
  const [targetPlan, setTargetPlan] = useState("pro_monthly");
  const [featuredTrack, setFeaturedTrack] = useState("");
  const [currency, setCurrency] = useState<"KES" | "USD">("KES");
  const [subject, setSubject] = useState(PAID_TEMPLATES[0].subject);
  const [headline, setHeadline] = useState(PAID_TEMPLATES[0].headline);
  const [message, setMessage] = useState(PAID_TEMPLATES[0].message);
  const [ctaUrl, setCtaUrl] = useState("");
  const [selectedEmails, setSelectedEmails] = useState<string[]>([]);
  const [customEmailsRaw, setCustomEmailsRaw] = useState("");

  // Inline single-plan promo code creator
  const [promoCode, setPromoCode] = useState("");
  const [discountType, setDiscountType] = useState<"percent" | "fixed">("percent");
  const [discountValue, setDiscountValue] = useState<number>(0);
  const [maxUses, setMaxUses] = useState<string>("");

  const [sending, setSending] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [logs, setLogs] = useState<any[]>([]);
  const [editingLog, setEditingLog] = useState<any>(null);

  const loadLogs = async () => {
    try {
      const res = await api.get("/admin/announcements");
      setLogs(res.data?.announcements || []);
    } catch {}
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const handleCsvImport = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result || "");
      setCustomEmailsRaw((prev) => (prev ? `${prev}\n${text}` : text));
      if (audienceType !== "selected_users") setAudienceType("custom_emails");
    };
    reader.readAsText(file);
  };

  const filteredUsers = users.filter((u) => {
    const r = (u.role || "student").toLowerCase();
    if (roleFilter === "student") return r === "student";
    if (roleFilter === "instructor") return r === "instructor";
    return true;
  });

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    setSending(true);
    setFeedback(null);
    try {
      const res = await api.post("/admin/announcements/send", {
        send_type: sendType,
        subject,
        headline,
        message,
        audience_type: audienceType,
        role_filter: roleFilter,
        target_plan: targetPlan,
        featured_track: featuredTrack,
        selected_emails: selectedEmails,
        custom_emails_raw: customEmailsRaw,
        currency,
        promo_code: sendType === "paid_invite" ? promoCode : "",
        discount_type: discountType,
        discount_value: Number(discountValue || 0),
        max_uses: maxUses ? Number(maxUses) : null,
        cta_url: ctaUrl || undefined,
      });
      setFeedback({
        type: "ok",
        text: `Sent ${res.data.sent_count} of ${res.data.recipient_count} email(s).${
          res.data.promo_code ? ` Promo ${res.data.promo_code} upserted for ${targetPlan}.` : ""
        }`,
      });
      await loadLogs();
    } catch (err: any) {
      setFeedback({
        type: "err",
        text: err?.response?.data?.detail || "Failed to send invites/announcement.",
      });
    } finally {
      setSending(false);
    }
  };

  const handleSaveEdit = async () => {
    if (!editingLog) return;
    try {
      await api.patch(`/admin/announcements/${editingLog.id}`, {
        subject: editingLog.subject,
        message: editingLog.message,
        featured_track: editingLog.featured_track,
      });
      setEditingLog(null);
      await loadLogs();
    } catch {}
  };

  const handleDeleteLog = async (id: string) => {
    try {
      await api.delete(`/admin/announcements/${id}`);
      await loadLogs();
    } catch {}
  };

  const templates = sendType === "paid_invite" ? PAID_TEMPLATES : FREE_TEMPLATES;

  return (
    <div className="space-y-8">
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-white">Invites &amp; Announcements</h2>
            <p className="text-xs text-slate-400">
              Send 600px branded emails with inline single-plan promo codes and full audit logging.
            </p>
          </div>
          <div className="inline-flex rounded-xl bg-slate-950 border border-slate-800 p-1 text-xs font-bold">
            {(
              [
                ["paid_invite", "Paid Checkout Invite"],
                ["free_invite", "Free / Direct Access"],
                ["announcement", "Announcement"],
              ] as [SendType, string][]
            ).map(([val, label]) => (
              <button
                key={val}
                type="button"
                onClick={() => setSendType(val)}
                className={`px-3 py-1.5 rounded-lg transition ${
                  sendType === val ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Dynamic Quick Templates */}
        {sendType !== "announcement" && (
          <div className="space-y-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Quick Templates ({sendType === "paid_invite" ? "Paid Checkout" : "Free / Direct Access"})
            </div>
            <div className="flex flex-wrap gap-2">
              {templates.map((tpl: any) => (
                <button
                  key={tpl.label}
                  type="button"
                  onClick={() => {
                    setSubject(tpl.subject);
                    setHeadline(tpl.headline);
                    setMessage(tpl.message);
                    if (sendType === "paid_invite" && tpl.promoCode !== undefined) {
                      setPromoCode(tpl.promoCode);
                      setDiscountType(tpl.discountType || "percent");
                      setDiscountValue(tpl.discountValue || 0);
                    }
                  }}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition"
                >
                  {tpl.label}
                </button>
              ))}
            </div>
          </div>
        )}

        <form onSubmit={handleSend} className="space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mr-1">
              Recipient Role:
            </span>
            {(
              [
                ["student", "Students Only"],
                ["instructor", "Instructors Only"],
                ["all", "Both (Students & Instructors)"],
              ] as const
            ).map(([val, lbl]) => (
              <button
                key={val}
                type="button"
                onClick={() => { setRoleFilter(val); setSelectedEmails([]); }}
                className={`px-3 py-1 rounded-full text-[11px] font-bold border transition ${
                  roleFilter === val
                    ? "bg-emerald-950/70 border-emerald-400 text-emerald-200"
                    : "bg-slate-950 border-slate-800 text-slate-400 hover:text-white"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>

          <div className="space-y-2">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-cyan-400">
              1. Choose Audience
            </label>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {(
                [
                  ["plan", "By Plan / Track"],
                  ["all_users", `All ${roleFilter === "student" ? "Students" : roleFilter === "instructor" ? "Instructors" : "Users"} (${filteredUsers.length})`],
                  ["selected_users", `Selected Users (${selectedEmails.length})`],
                  ["custom_emails", "Custom Emails Only"],
                ] as [AudienceType, string][]
              ).map(([val, label]) => (
                <button
                  key={val}
                  type="button"
                  onClick={() => setAudienceType(val)}
                  className={`px-3 py-2 rounded-xl text-xs font-bold border transition ${
                    audienceType === val
                      ? "bg-cyan-950/60 border-cyan-400 text-white"
                      : "bg-slate-950 border-slate-800 text-slate-400 hover:text-white"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Target Plan</label>
              <select
                value={targetPlan}
                onChange={(e) => setTargetPlan(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"
              >
                <option value="pro_monthly">Pro Monthly</option>
                <option value="pro_quarterly">Pro Quarterly</option>
                <option value="track_pass">Academic Track Pass</option>
                <option value="cert_unlock">Single Certificate Unlock</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">
                Featured Track / Lab Label (Optional)
              </label>
              <input
                type="text"
                value={featuredTrack}
                onChange={(e) => setFeaturedTrack(e.target.value)}
                placeholder="e.g. CCNA Enterprise Networking"
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"
              />
            </div>
          </div>

          {audienceType === "selected_users" && (
            <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 max-h-40 overflow-y-auto space-y-1">
              {filteredUsers.map((u: any) => (
                <label key={u.email} className="flex items-center gap-2 text-xs text-slate-300">
                  <input
                    type="checkbox"
                    checked={selectedEmails.includes(u.email)}
                    onChange={(e) =>
                      setSelectedEmails((prev) =>
                        e.target.checked ? [...prev, u.email] : prev.filter((x) => x !== u.email)
                      )
                    }
                  />
                  <span>{u.full_name || "Unnamed"} ({u.email})</span>
                </label>
              ))}
            </div>
          )}

          {(audienceType === "custom_emails" || audienceType === "selected_users") && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-300">
                  {audienceType === "selected_users" ? "Additional / Custom Emails (optional — comma, space, or newline separated)" : "Custom Emails (comma, space, or newline separated)"}
                </label>
                <label className="text-xs text-emerald-400 hover:text-emerald-300 cursor-pointer font-semibold">
                  Import CSV/TXT
                  <input type="file" accept=".csv,.txt" onChange={handleCsvImport} className="hidden" />
                </label>
              </div>
              <textarea
                rows={3}
                value={customEmailsRaw}
                onChange={(e) => setCustomEmailsRaw(e.target.value)}
                placeholder="learner1@example.com, learner2@example.com"
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white font-mono"
              />
            </div>
          )}

          {/* Inline Single-Plan Promo Code Creator */}
          {sendType === "paid_invite" && (
            <div className="bg-emerald-950/30 border border-emerald-500/30 rounded-xl p-4 space-y-3">
              <div className="text-xs font-bold text-emerald-300">
                Inline Promo Code Creator (scoped strictly to {targetPlan})
              </div>
              <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
                <input
                  type="text"
                  value={promoCode}
                  onChange={(e) => setPromoCode(e.target.value.toUpperCase())}
                  placeholder="CODE (blank = full price)"
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs font-mono text-white uppercase"
                />
                <select
                  value={discountType}
                  onChange={(e) => setDiscountType(e.target.value as "percent" | "fixed")}
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
                >
                  <option value="percent">Percentage (%)</option>
                  <option value="fixed">Fixed Amount ({currency})</option>
                </select>
                <input
                  type="number"
                  min={0}
                  value={discountValue}
                  onChange={(e) => setDiscountValue(Number(e.target.value))}
                  placeholder="Discount Value"
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
                />
                <select
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value as "KES" | "USD")}
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
                >
                  <option value="KES">KES</option>
                  <option value="USD">USD</option>
                </select>
                <input
                  type="number"
                  min={1}
                  value={maxUses}
                  onChange={(e) => setMaxUses(e.target.value)}
                  placeholder="Max Uses (optional)"
                  className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
                />
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input
              type="text"
              required
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Email Subject"
              className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"
            />
            <input
              type="text"
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              placeholder="Card Headline"
              className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"
            />
          </div>

          <textarea
            rows={4}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Personal note / announcement message..."
            className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"
          />

          {sendType !== "paid_invite" && (
            <input
              type="text"
              value={ctaUrl}
              onChange={(e) => setCtaUrl(e.target.value)}
              placeholder="Optional custom CTA URL (defaults to /dashboard)"
              className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs text-white"
            />
          )}

          {feedback && (
            <div
              className={`rounded-xl px-4 py-2.5 text-xs font-semibold ${
                feedback.type === "ok"
                  ? "bg-emerald-950/60 border border-emerald-500/40 text-emerald-300"
                  : "bg-rose-950/60 border border-rose-500/40 text-rose-300"
              }`}
            >
              {feedback.text}
            </div>
          )}

          <button
            type="submit"
            disabled={sending}
            className="px-5 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold transition"
          >
            {sending ? "Sending..." : "Send Now & Log to History"}
          </button>
        </form>
      </div>

      {/* Recent Announcements & Invites History Table (Full CRUD) */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-white">Recent Announcements &amp; Invites</h3>
          <button
            type="button"
            onClick={loadLogs}
            className="text-xs text-emerald-400 hover:text-emerald-300 font-semibold"
          >
            Refresh
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 pr-3">Type</th>
                <th className="py-2 pr-3">Subject</th>
                <th className="py-2 pr-3">Plan / Promo</th>
                <th className="py-2 pr-3">Sent</th>
                <th className="py-2 pr-3">Date</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-200">
              {logs.map((r) => (
                <tr key={r.id}>
                  <td className="py-2.5 pr-3 uppercase text-[10px] font-bold text-cyan-300">{r.send_type}</td>
                  <td className="py-2.5 pr-3">{r.subject}</td>
                  <td className="py-2.5 pr-3 font-mono text-[11px]">
                    {r.target_plan || "-"} {r.promo_code ? `(${r.promo_code})` : ""}
                  </td>
                  <td className="py-2.5 pr-3">{r.sent_count}/{r.recipient_count}</td>
                  <td className="py-2.5 pr-3 text-slate-400">
                    {r.created_at ? new Date(r.created_at).toLocaleString() : "-"}
                  </td>
                  <td className="py-2.5 space-x-2">
                    <button
                      type="button"
                      onClick={() => setEditingLog({ ...r })}
                      className="text-emerald-400 hover:underline font-semibold"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteLog(r.id)}
                      className="text-rose-400 hover:underline font-semibold"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
              {logs.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-slate-500">
                    No announcements or invites logged yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Modal */}
      {editingLog && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl p-6 w-full max-w-md space-y-4">
            <h4 className="text-sm font-bold text-white">Edit Log Entry</h4>
            <input
              type="text"
              value={editingLog.subject}
              onChange={(e) => setEditingLog({ ...editingLog, subject: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
            />
            <textarea
              rows={3}
              value={editingLog.message || ""}
              onChange={(e) => setEditingLog({ ...editingLog, message: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setEditingLog(null)}
                className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-300"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleSaveEdit}
                className="px-3 py-1.5 rounded-lg bg-emerald-500 text-xs font-bold text-slate-950"
              >
                Save Changes
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
