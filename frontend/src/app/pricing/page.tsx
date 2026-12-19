"use client";

import { useEffect, useState, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  CheckCircle2,
  ShieldCheck,
  Award,
  ArrowRight,
  ArrowLeft,
  Sparkles,
  Tag,
} from "lucide-react";
import { api } from "@/lib/api";
import PublicHeader from "@/components/PublicHeader";

function PricingContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const refParam = searchParams?.get("reference");
  const invitePlan = searchParams?.get("plan") || "";
  const invitePromo = (searchParams?.get("promo") || "").trim().toUpperCase();
  const inviteEmail = searchParams?.get("email") || "";
  const inviteName = searchParams?.get("name") || "";
  const inviteLabel = searchParams?.get("label") || "";

  const [plans, setPlans] = useState<any[]>([]);
  const [entitlement, setEntitlement] = useState<any>(null);
  const [currency, setCurrency] = useState<"KES" | "USD">("KES");
  const [processingCode, setProcessingCode] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [selectedTrack, setSelectedTrack] = useState<string>("networking");

  // Editable pre-filled learner details from invite links
  const [checkoutName, setCheckoutName] = useState<string>(inviteName);
  const [checkoutEmail, setCheckoutEmail] = useState<string>(inviteEmail);

  // Global promo bar state
  const [globalPromoCode, setGlobalPromoCode] = useState<string>("");
  const [globalVoucher, setGlobalVoucher] = useState<any>(null);
  const [globalPromoError, setGlobalPromoError] = useState<string | null>(null);
  const [validatingGlobal, setValidatingGlobal] = useState<boolean>(false);

  // Isolated per-card promo state
  const [cardPromoOpen, setCardPromoOpen] = useState<string | null>(null);
  const [cardPromoInputs, setCardPromoInputs] = useState<Record<string, string>>({});
  const [cardVouchers, setCardVouchers] = useState<Record<string, any>>({});
  const [cardPromoErrors, setCardPromoErrors] = useState<Record<string, string>>({});
  const [validatingCardCode, setValidatingCardCode] = useState<string | null>(null);

  const voucherMatchesPlan = (voucher: any, planCode: string) => {
    if (!voucher || planCode === "explorer") return false;
    return (
      voucher.target_scope === "all" ||
      voucher.target_scope === planCode ||
      (planCode === "track_pass" && voucher.target_scope === selectedTrack)
    );
  };

  const handleApplyGlobalPromo = async (codeOverride?: string) => {
    const clean = (codeOverride ?? globalPromoCode).trim().toUpperCase();
    if (!clean) {
      setGlobalVoucher(null);
      setGlobalPromoError("Enter a promo voucher code.");
      return;
    }
    setValidatingGlobal(true);
    setGlobalPromoError(null);
    const candidates = ["pro_monthly", "track_pass", "pro_quarterly", "cert_unlock"];
    let matched = null;
    let lastErr = "Invalid or expired promo code.";
    for (const planCode of candidates) {
      try {
        const res = await api.post("/billing/vouchers/validate", {
          code: clean,
          product_code: planCode,
          currency,
          track_slug: planCode === "track_pass" ? selectedTrack : undefined,
        });
        matched = res.data;
        break;
      } catch (err: any) {
        lastErr = err?.response?.data?.detail || lastErr;
      }
    }
    if (matched) {
      setGlobalVoucher(matched);
    } else {
      setGlobalVoucher(null);
      setGlobalPromoError(lastErr);
    }
    setValidatingGlobal(false);
  };

  const handleApplyCardPromo = async (planCode: string, codeOverride?: string) => {
    const clean = (codeOverride ?? cardPromoInputs[planCode] ?? "").trim().toUpperCase();
    if (!clean) {
      setCardVouchers((prev) => {
        const copy = { ...prev };
        delete copy[planCode];
        return copy;
      });
      setCardPromoErrors((prev) => ({ ...prev, [planCode]: "Enter a code for this plan." }));
      return;
    }
    setValidatingCardCode(planCode);
    setCardPromoErrors((prev) => {
      const copy = { ...prev };
      delete copy[planCode];
      return copy;
    });
    try {
      const res = await api.post("/billing/vouchers/validate", {
        code: clean,
        product_code: planCode,
        currency,
        track_slug: planCode === "track_pass" ? selectedTrack : undefined,
      });
      setCardVouchers((prev) => ({ ...prev, [planCode]: res.data }));
      setCardPromoOpen(null);
    } catch (err: any) {
      setCardVouchers((prev) => {
        const copy = { ...prev };
        delete copy[planCode];
        return copy;
      });
      setCardPromoErrors((prev) => ({
        ...prev,
        [planCode]: err?.response?.data?.detail || "Code not valid for this plan.",
      }));
    } finally {
      setValidatingCardCode(null);
    }
  };

  // Auto-apply invite promo strictly to the targeted plan card
  useEffect(() => {
    if (inviteName) setCheckoutName(inviteName);
    if (inviteEmail) setCheckoutEmail(inviteEmail);
    if (invitePromo && invitePlan) {
      setCardPromoInputs((prev) => ({ ...prev, [invitePlan]: invitePromo }));
      handleApplyCardPromo(invitePlan, invitePromo);
    } else if (invitePromo && !invitePlan) {
      setGlobalPromoCode(invitePromo);
      handleApplyGlobalPromo(invitePromo);
    }
  }, [invitePlan, invitePromo, inviteEmail, inviteName]);

  useEffect(() => {
    if (globalVoucher && globalPromoCode.trim()) {
      handleApplyGlobalPromo();
    }
    Object.keys(cardVouchers).forEach((planCode) => {
      if (cardPromoInputs[planCode]?.trim()) {
        handleApplyCardPromo(planCode);
      }
    });
  }, [currency, selectedTrack]);

  const loadBilling = async () => {
    try {
      const res = await api.get("/billing/plans");
      setPlans(res.data.plans || []);
      setEntitlement(res.data.entitlement || null);
    } catch {}
  };

  useEffect(() => {
    loadBilling();
  }, []);

  useEffect(() => {
    if (!refParam) return;
    api
      .get(`/billing/verify/${encodeURIComponent(refParam)}`)
      .then((res) => {
        if (res.data?.status === "success") {
          setBanner("Payment verified! Your CyberRange entitlement and credentials have been activated.");
          loadBilling();
        }
      })
      .catch(() => {});
  }, [refParam]);

  const handleCheckout = async (code: string) => {
    if (!entitlement) {
      const q = new URLSearchParams({ plan: code });
      if (checkoutEmail) q.set("email", checkoutEmail);
      if (checkoutName) q.set("name", checkoutName);
      const activeCode =
        cardVouchers[code]?.code ||
        (voucherMatchesPlan(globalVoucher, code) ? globalVoucher?.code : "");
      if (activeCode) q.set("promo", activeCode);
      router.push(`/register?${q.toString()}`);
      return;
    }
    setProcessingCode(code);
    setBanner(null);
    try {
      const res = await api.post("/billing/initialize", {
        product_code: code,
        currency,
        track_slug: code === "track_pass" ? selectedTrack : undefined,
        voucher_code:
          cardVouchers[code]?.code ||
          (voucherMatchesPlan(globalVoucher, code) ? globalVoucher?.code : undefined) ||
          undefined,
      });
      if (res.data?.message) {
        setBanner(res.data.message);
        await loadBilling();
      } else if (res.data?.authorization_url) {
        window.location.href = res.data.authorization_url;
      }
    } catch (e: any) {
      if (e?.response?.status === 401) {
        router.push(`/register?plan=${encodeURIComponent(code)}`);
        return;
      }
      setBanner(e?.response?.data?.detail || "Unable to start checkout.");
    } finally {
      setProcessingCode(null);
    }
  };

  const visiblePlans = plans.filter((p) => p.code !== "cohort_seat");
  const showWelcomeBanner = Boolean(inviteName || inviteEmail || invitePlan || invitePromo);

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      <PublicHeader />
      <div className="max-w-7xl mx-auto w-full px-6 py-8 space-y-8">
        {/* Contextual Back Navigation */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/70 pb-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-xs sm:text-sm font-medium text-slate-300 hover:text-emerald-400 transition"
          >
            <ArrowLeft className="w-4 h-4" /> Back to Home
          </Link>
          <div className="inline-flex items-center rounded-xl bg-slate-900 border border-slate-800 p-1">
            <button
              type="button"
              onClick={() => setCurrency("KES")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition ${
                currency === "KES" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
              }`}
            >
              KES (M-Pesa / Card)
            </button>
            <button
              type="button"
              onClick={() => setCurrency("USD")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition ${
                currency === "USD" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
              }`}
            >
              USD (Global)
            </button>
          </div>
        </div>

        {/* Welcome Banner for Invite Links */}
        {showWelcomeBanner && (
          <div className="bg-cyan-950/50 border border-cyan-500/40 rounded-2xl p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-cyan-300">
                <Sparkles className="w-3.5 h-3.5" /> Personal Invitation
              </div>
              <p className="text-sm text-slate-100">
                {inviteName ? `Welcome back, ${inviteName}! ` : "Welcome! "}
                Your invited plan
                {invitePromo ? ` and promo code ${invitePromo}` : ""} are ready below
                {inviteLabel ? ` · Featured: ${inviteLabel}` : ""} - or explore our other plans.
              </p>
            </div>
            {(inviteName || inviteEmail) && (
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  value={checkoutName}
                  onChange={(e) => setCheckoutName(e.target.value)}
                  placeholder="Full name"
                  className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white w-40"
                />
                <input
                  type="email"
                  value={checkoutEmail}
                  onChange={(e) => setCheckoutEmail(e.target.value)}
                  placeholder="Email address"
                  className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white w-52"
                />
              </div>
            )}
          </div>
        )}

        {banner && (
          <div className="rounded-xl bg-emerald-950/60 border border-emerald-500/40 px-4 py-3 text-sm text-emerald-200">
            {banner}
          </div>
        )}

        {/* Active Learning Entitlement Status */}
        {entitlement && (
          <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="flex items-center gap-3">
              <ShieldCheck className="w-5 h-5 text-emerald-400" />
              <div>
                <div className="text-slate-400">Active Learning Entitlement</div>
                <div className="text-sm font-bold text-white uppercase">
                  {entitlement.effective_tier || "Explorer"}
                </div>
              </div>
            </div>
            <div className="text-slate-400">
              Strong fundamentals · Hands-on labs · Verifiable certificates
            </div>
          </div>
        )}

        {/* Global Promo Code & Track Selection Strip */}
        <div className="bg-gradient-to-r from-emerald-950/60 via-slate-900 to-cyan-950/50 border border-emerald-500/40 rounded-2xl p-5 shadow-lg shadow-emerald-950/20 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-400">
              <Tag className="w-3.5 h-3.5" /> Have a Global Promo Code?
            </span>
            <input
              type="text"
              value={globalPromoCode}
              onChange={(e) => setGlobalPromoCode(e.target.value.toUpperCase())}
              placeholder="GLOBAL PROMO (ALL ELIGIBLE)"
              className="px-3.5 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs font-mono text-white uppercase w-56"
            />
            <button
              type="button"
              onClick={() => handleApplyGlobalPromo()}
              disabled={validatingGlobal}
              className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold transition"
            >
              {validatingGlobal ? "Checking..." : "Apply Across Plans"}
            </button>
            {globalVoucher && (
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
                <span>
                  ✓ {globalVoucher.code}: {globalVoucher.discount_label} (
                  {globalVoucher.target_scope === "all" ? "All Plans" : globalVoucher.target_scope})
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setGlobalVoucher(null);
                    setGlobalPromoCode("");
                    setGlobalPromoError(null);
                  }}
                  className="text-slate-300 hover:text-white ml-1"
                >
                  ✕
                </button>
              </div>
            )}
            {globalPromoError && (
              <span className="text-xs text-rose-400 font-medium">{globalPromoError}</span>
            )}
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Track Pass Domain:</span>
            <select
              value={selectedTrack}
              onChange={(e) => setSelectedTrack(e.target.value)}
              className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-slate-200 text-xs font-semibold"
            >
              <option value="networking">Enterprise Networking</option>
              <option value="cybersecurity">Cybersecurity</option>
              <option value="automation">Network Automation</option>
              <option value="cloud">Cloud Infrastructure</option>
              <option value="ai_ml">AI / ML Engineering</option>
            </select>
          </div>
        </div>

        {/* Main Pricing Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {visiblePlans.map((p) => {
            const isCurrent = entitlement?.effective_tier === p.code;
            const isPopular = p.code === "pro_monthly";
            const isInvitedPlan = invitePlan === p.code;
            const baseAmount = currency === "KES" ? Number(p.kes) : Number(p.usd);
            const cardVoucher = cardVouchers[p.code] || null;
            const activeVoucherForCard =
              cardVoucher || (voucherMatchesPlan(globalVoucher, p.code) ? globalVoucher : null);
            const scopeMatches = Boolean(activeVoucherForCard) && p.code !== "explorer";
            const pctValue =
              activeVoucherForCard?.discount_type === "percent"
                ? Number(activeVoucherForCard.discount_label.replace(/[^0-9]/g, "") || 0)
                : 0;
            const isTrueHundredPercent =
              activeVoucherForCard?.discount_type === "percent" && pctValue >= 100;

            let discountedAmount = baseAmount;
            if (scopeMatches && activeVoucherForCard) {
              if (isTrueHundredPercent) {
                discountedAmount = 0;
              } else if (activeVoucherForCard.discount_type === "percent") {
                const raw = (baseAmount * (100 - pctValue)) / 100;
                discountedAmount =
                  currency === "KES"
                    ? Math.max(1, Math.round(raw))
                    : Number(Math.max(0.01, raw).toFixed(2));
              } else {
                const raw = baseAmount - Number(activeVoucherForCard.discount_major || 0);
                discountedAmount =
                  currency === "KES"
                    ? Math.max(0, Math.round(raw))
                    : Number(Math.max(0, raw).toFixed(2));
              }
            }

            const formatMoney = (val: number) =>
              currency === "KES"
                ? `KES ${val.toLocaleString()}`
                : Number.isInteger(val)
                ? `$${val}`
                : `$${val.toFixed(2)}`;

            const priceLabel =
              p.code === "explorer"
                ? "Free"
                : discountedAmount === 0 && scopeMatches
                ? currency === "KES"
                  ? "KES 0 (FREE)"
                  : "$0 (FREE)"
                : formatMoney(discountedAmount);

            return (
              <div
                key={p.code}
                className={`rounded-2xl p-6 flex flex-col justify-between border transition ${
                  isInvitedPlan
                    ? "bg-slate-900 border-cyan-400 shadow-lg shadow-cyan-950/40"
                    : isPopular
                    ? "bg-slate-900 border-emerald-500/60 shadow-lg shadow-emerald-950/30"
                    : "bg-slate-900/60 border-slate-800"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <h3 className="text-lg font-bold text-white">{p.name}</h3>
                    {isInvitedPlan ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 text-[10px] font-bold uppercase">
                        Invited
                      </span>
                    ) : isPopular ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-[10px] font-bold uppercase">
                        Popular
                      </span>
                    ) : null}
                  </div>
                  <p className="text-xs text-slate-400 mb-5">{p.description}</p>

                  <div className="text-3xl font-extrabold text-white mb-5">
                    {scopeMatches && baseAmount > discountedAmount && activeVoucherForCard && (
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-sm font-mono line-through text-slate-500">
                          {formatMoney(baseAmount)}
                        </span>
                        <span className="px-2 py-0.5 rounded-md bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 text-[11px] font-extrabold uppercase tracking-wide">
                          {activeVoucherForCard.discount_label}
                        </span>
                      </div>
                    )}
                    {priceLabel}
                    {p.billing_type === "recurring_monthly" && (
                      <span className="text-xs font-normal text-slate-400"> / month</span>
                    )}
                    {p.billing_type === "recurring_quarterly" && (
                      <span className="text-xs font-normal text-slate-400"> / 3 months</span>
                    )}
                  </div>

                  <ul className="space-y-2.5 text-xs text-slate-300 mb-6">
                    {(p.highlights || []).map((h: string, i: number) => (
                      <li key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                        <span>{h}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {p.code === "explorer" ? (
                  entitlement ? (
                    <div className="w-full py-2.5 rounded-xl bg-slate-800 text-center text-xs font-bold text-slate-300">
                      {isCurrent ? "Current Default Tier" : "Included Free"}
                    </div>
                  ) : (
                    <Link
                      href="/register?plan=explorer"
                      className="w-full py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white border border-slate-700 text-xs font-bold transition flex items-center justify-center gap-1.5"
                    >
                      Create Free Explorer Account <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  )
                ) : (
                  <div className="space-y-2.5">
                    {cardPromoOpen === p.code ? (
                      <div className="space-y-1">
                        <div className="flex items-center gap-1.5">
                          <input
                            type="text"
                            value={cardPromoInputs[p.code] || ""}
                            onChange={(e) =>
                              setCardPromoInputs((prev) => ({
                                ...prev,
                                [p.code]: e.target.value.toUpperCase(),
                              }))
                            }
                            placeholder={`CODE FOR ${p.name.split("(")[0].trim().toUpperCase()}`}
                            className="flex-1 min-w-0 px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-[11px] font-mono text-white uppercase"
                          />
                          <button
                            type="button"
                            onClick={() => handleApplyCardPromo(p.code)}
                            disabled={validatingCardCode === p.code}
                            className="px-2.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-[11px] font-bold shrink-0"
                          >
                            {validatingCardCode === p.code ? "..." : "Apply"}
                          </button>
                          <button
                            type="button"
                            onClick={() => setCardPromoOpen(null)}
                            className="px-2 py-1.5 rounded-lg bg-slate-800 text-slate-400 hover:text-white text-[11px]"
                          >
                            ✕
                          </button>
                        </div>
                        {cardPromoErrors[p.code] && (
                          <p className="text-[11px] text-rose-400">{cardPromoErrors[p.code]}</p>
                        )}
                      </div>
                    ) : (
                      <div className="flex items-center justify-between text-[11px]">
                        <button
                          type="button"
                          onClick={() => setCardPromoOpen(p.code)}
                          className="text-emerald-400 hover:text-emerald-300 font-semibold underline underline-offset-2"
                        >
                          {cardVoucher
                            ? `✓ ${cardVoucher.code} (Plan-only)`
                            : scopeMatches && activeVoucherForCard
                            ? `✓ ${activeVoucherForCard.code} (Global)`
                            : "Apply plan promo code"}
                        </button>
                        {cardVoucher ? (
                          <button
                            type="button"
                            onClick={() => {
                              setCardVouchers((prev) => {
                                const copy = { ...prev };
                                delete copy[p.code];
                                return copy;
                              });
                              setCardPromoInputs((prev) => ({ ...prev, [p.code]: "" }));
                            }}
                            className="text-slate-400 hover:text-rose-300 font-semibold"
                          >
                            Remove ✕
                          </button>
                        ) : (
                          scopeMatches &&
                          activeVoucherForCard && (
                            <span className="text-emerald-300 font-bold">
                              {activeVoucherForCard.discount_label}
                            </span>
                          )
                        )}
                      </div>
                    )}

                    <button
                      onClick={() => handleCheckout(p.code)}
                      disabled={processingCode === p.code}
                      className={`w-full py-2.5 rounded-xl text-xs font-bold transition flex items-center justify-center gap-1.5 ${
                        isPopular || isInvitedPlan
                          ? "bg-emerald-500 hover:bg-emerald-400 text-slate-950"
                          : "bg-slate-800 hover:bg-slate-700 text-white border border-slate-700"
                      }`}
                    >
                      {p.code === "cert_unlock" ? (
                        <Award className="w-4 h-4" />
                      ) : (
                        <ShieldCheck className="w-4 h-4" />
                      )}
                      {processingCode === p.code
                        ? "Initializing Checkout..."
                        : scopeMatches
                        ? `Continue (${priceLabel})`
                        : !entitlement
                        ? `Get Started with ${p.name.split("(")[0].trim()}`
                        : isCurrent
                        ? "Extend / Renew Plan"
                        : `Select ${p.name.split("(")[0].trim()}`}
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export default function PricingPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950" />}>
      <PricingContent />
    </Suspense>
  );
}
