"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import PublicHeader from "@/components/PublicHeader";
import { ArrowLeft } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Cpu,
  KeyRound,
  Layers,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";

const COMPARISON_ROWS = [
  {
    feature: "Curriculum & Lab Environment Access",
    explorer: "Introductory Preview Modules",
    trackPass: "Full Chosen Track (60 Days)",
    pro: "Unlimited All 5 Domains",
  },
  {
    feature: "Academic Tracks, Theory Modules & Guided Labs",
    explorer: "Introductory preview labs",
    trackPass: "1 chosen Academic Track",
    pro: "All Academic Tracks unlocked",
  },
  {
    feature: "Full Theory Curriculum, Multi-Node Topologies & Capstone Labs",
    explorer: "Limited single-node preview",
    trackPass: "Full track topologies",
    pro: "All topologies + priority queue",
  },
  {
    feature: "Official Unwatermarked PDF Certificates",
    explorer: "Watermarked preview only",
    trackPass: "All track certificates included",
    pro: "Unlimited across all tracks",
  },
  {
    feature: "Public Employer Verification (/verify/{id})",
    explorer: "Unlocked per certificate (KES 450 / $4)",
    trackPass: "Included for unlocked track",
    pro: "Included for every credential",
  },
];

function PricingContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const refParam = searchParams?.get("reference");
  const [plans, setPlans] = useState<any[]>([]);
  const [entitlement, setEntitlement] = useState<any>(null);
  const [currency, setCurrency] = useState<"KES" | "USD">("KES");
  const [processingCode, setProcessingCode] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [selectedTrack, setSelectedTrack] = useState<string>("networking");
  const [promoCode, setPromoCode] = useState<string>("");
  const [appliedVoucher, setAppliedVoucher] = useState<any>(null);
  const [promoError, setPromoError] = useState<string | null>(null);
  const [validatingPromo, setValidatingPromo] = useState<boolean>(false);
  const [cardPromoOpen, setCardPromoOpen] = useState<string | null>(null);

  const handleApplyPromo = async (targetPlanCode = "pro_monthly") => {
    const clean = promoCode.trim().toUpperCase();
    if (!clean) {
      setAppliedVoucher(null);
      setPromoError("Enter a promo voucher code.");
      return;
    }
    setValidatingPromo(true);
    setPromoError(null);
    try {
      const res = await api.post("/billing/vouchers/validate", {
        code: clean,
        product_code: targetPlanCode,
        currency,
        track_slug: targetPlanCode === "track_pass" ? selectedTrack : undefined,
      });
      setAppliedVoucher(res.data);
    } catch (err: any) {
      const fallbackCodes = ["track_pass", "pro_monthly", "pro_quarterly", "cert_unlock"].filter((c) => c !== targetPlanCode);
      let matched = null;
      for (const alt of fallbackCodes) {
        try {
          const r = await api.post("/billing/vouchers/validate", {
            code: clean,
            product_code: alt,
            currency,
            track_slug: alt === "track_pass" ? selectedTrack : undefined,
          });
          matched = r.data;
          break;
        } catch {}
      }
      if (matched) {
        setAppliedVoucher(matched);
      } else {
        setAppliedVoucher(null);
        setPromoError(err?.response?.data?.detail || "Invalid or expired promo code.");
      }
    } finally {
      setValidatingPromo(false);
    }
  };

  useEffect(() => {
    if (appliedVoucher && promoCode.trim()) {
      handleApplyPromo(appliedVoucher.target_scope && appliedVoucher.target_scope !== "all" ? appliedVoucher.target_scope : "pro_monthly");
    }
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
      router.push(`/register?plan=${encodeURIComponent(code)}`);
      return;
    }
    setProcessingCode(code);
    setBanner(null);
    try {
      const res = await api.post("/billing/initialize", {
        product_code: code,
        currency,
        track_slug: code === "track_pass" ? selectedTrack : undefined,
        voucher_code: appliedVoucher?.code || undefined,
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

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      <PublicHeader />
      <div className="max-w-7xl mx-auto w-full px-6 py-8 space-y-12">
        {/* Contextual Back Navigation */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/70 pb-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-xs sm:text-sm font-medium text-slate-300 hover:text-emerald-400 transition"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to CyberRange Home
          </Link>
          <div className="flex items-center gap-4 text-xs text-slate-400">
            <Link href="/#catalog" className="hover:text-white transition">
              Browse Courses
            </Link>
            <span>•</span>
            <Link href="/enrol/claim" className="text-cyan-300 hover:text-cyan-200 transition">
              Have an Access Code? Redeem Pass →
            </Link>
          </div>
        </div>
      {/* Header & Currency Switch */}
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-2xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold uppercase mb-3">
            <Sparkles className="w-3.5 h-3.5" /> Structured Courses, Cloud Lab Compute &amp; Verified Credentials
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Start Free. Upgrade When You&apos;re Ready to Build &amp; Certify.
          </h1>
          <p className="text-sm sm:text-base text-slate-400 mt-2 leading-relaxed">
            Start learning foundational theory and conceptual courses free, unlock individual course certificates on demand, or upgrade for full access across Enterprise Networking, Cybersecurity, Automation, Cloud Native, and AI/ML.
          </p>
        </div>

        <div className="inline-flex rounded-xl bg-slate-900 border border-slate-800 p-1 text-xs font-bold">
          <button
            onClick={() => setCurrency("KES")}
            className={`px-3.5 py-2 rounded-lg transition ${
              currency === "KES" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
            }`}
          >
            KES (M-Pesa / Card)
          </button>
          <button
            onClick={() => setCurrency("USD")}
            className={`px-3.5 py-2 rounded-lg transition ${
              currency === "USD" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
            }`}
          >
            USD (Global)
          </button>
        </div>
      </div>

      {banner && (
        <div className="px-4 py-3 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-sm font-medium">
          {banner}
        </div>
      )}

      {/* Authenticated Learning Entitlement Status */}
      {entitlement && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400 shrink-0">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[11px] text-slate-400 uppercase font-bold tracking-wider">
                Active Learning Entitlement
              </div>
              <div className="text-base font-extrabold text-white">{entitlement.tier_name}</div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-6 text-xs">
            <div>
              <div className="text-slate-400">Access Scope</div>
              <div className="font-bold text-emerald-400">
                {entitlement.effective_tier === "explorer"
                  ? "Introductory Modules & Sandbox Preview"
                  : "Full Curriculum, Guided Labs & Official Certificates"}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Status</div>
              <div className="font-bold text-white">Active</div>
            </div>
          </div>
        </div>
      )}

      {/* Promo Code & Track Selection Strip */}
      <div className="bg-gradient-to-r from-emerald-950/60 via-slate-900 to-cyan-950/50 border border-emerald-500/40 rounded-2xl p-5 shadow-lg shadow-emerald-950/20 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            Have a Promo Code?
          </span>
          <input
            type="text"
            value={promoCode}
            onChange={(e) => setPromoCode(e.target.value.toUpperCase())}
            placeholder="ENTER CODE (E.G. CYBER40OFF)"
            className="px-3.5 py-2 rounded-xl bg-slate-950 border border-slate-700 text-xs font-mono text-white uppercase w-56"
          />
          <button
            type="button"
            onClick={() => handleApplyPromo("pro_monthly")}
            disabled={validatingPromo}
            className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold transition"
          >
            {validatingPromo ? "Checking..." : "Apply Code"}
          </button>
          {appliedVoucher && (
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
              <span>
                ✓ {appliedVoucher.code}: {appliedVoucher.discount_label}
              </span>
              <button
                type="button"
                onClick={() => {
                  setAppliedVoucher(null);
                  setPromoCode("");
                  setPromoError(null);
                }}
                className="text-slate-300 hover:text-white ml-1"
              >
                ✕
              </button>
            </div>
          )}
          {promoError && <span className="text-xs text-rose-400 font-medium">{promoError}</span>}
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
          const baseAmount = currency === "KES" ? Number(p.kes) : Number(p.usd);
          const pctValue =
            appliedVoucher?.discount_type === "percent"
              ? Number(appliedVoucher.discount_label.replace(/[^0-9]/g, "") || 0)
              : 0;
          const isTrueHundredPercent =
            appliedVoucher?.discount_type === "percent" && pctValue >= 100;
          const scopeMatches =
            Boolean(appliedVoucher) &&
            p.code !== "explorer" &&
            (appliedVoucher.target_scope === "all" ||
              appliedVoucher.target_scope === p.code ||
              (p.code === "track_pass" && appliedVoucher.target_scope === selectedTrack));

          let discountedAmount = baseAmount;
          if (scopeMatches) {
            if (isTrueHundredPercent) {
              discountedAmount = 0;
            } else if (appliedVoucher.discount_type === "percent") {
              const raw = (baseAmount * (100 - pctValue)) / 100;
              discountedAmount =
                currency === "KES"
                  ? Math.max(1, Math.round(raw))
                  : Number(Math.max(0.01, raw).toFixed(2));
            } else {
              const raw = baseAmount - Number(appliedVoucher.discount_major || 0);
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
              className={`rounded-2xl p-6 border flex flex-col justify-between transition ${
                isPopular
                  ? "bg-slate-900 border-emerald-500/60 shadow-lg shadow-emerald-500/10"
                  : "bg-slate-900/80 border-slate-800"
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className="text-xs font-mono uppercase tracking-wider text-emerald-400">
                    {p.billing_type.replace("_", " ")}
                  </span>
                  {isPopular && (
                    <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-[11px] font-bold">
                      BEST VALUE • MOST POPULAR
                    </span>
                  )}
                </div>
                <h2 className="text-xl font-bold text-white mb-2">{p.name}</h2>
                <div className="text-3xl font-extrabold text-white mb-5">
                  {scopeMatches && baseAmount > discountedAmount && (
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-sm font-mono line-through text-slate-500">
                        {formatMoney(baseAmount)}
                      </span>
                      <span className="px-2 py-0.5 rounded-md bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 text-[11px] font-extrabold uppercase tracking-wide">
                        {appliedVoucher.discount_label}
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
                    <div className="flex items-center gap-1.5">
                      <input
                        type="text"
                        value={promoCode}
                        onChange={(e) => setPromoCode(e.target.value.toUpperCase())}
                        placeholder="PROMO CODE"
                        className="flex-1 min-w-0 px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-[11px] font-mono text-white uppercase"
                      />
                      <button
                        type="button"
                        onClick={() => handleApplyPromo(p.code)}
                        disabled={validatingPromo}
                        className="px-2.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-[11px] font-bold shrink-0"
                      >
                        {validatingPromo ? "..." : "Apply"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setCardPromoOpen(null)}
                        className="px-2 py-1.5 rounded-lg bg-slate-800 text-slate-400 hover:text-white text-[11px]"
                      >
                        ✕
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center justify-between text-[11px]">
                      <button
                        type="button"
                        onClick={() => setCardPromoOpen(p.code)}
                        className="text-emerald-400 hover:text-emerald-300 font-semibold underline underline-offset-2"
                      >
                        {scopeMatches ? `✓ ${appliedVoucher.code} applied` : "Apply promo code"}
                      </button>
                      {scopeMatches && (
                        <span className="text-emerald-300 font-bold">{appliedVoucher.discount_label}</span>
                      )}
                    </div>
                  )}

                  <button
                    onClick={() => handleCheckout(p.code)}
                    disabled={processingCode === p.code}
                    className={`w-full py-2.5 rounded-xl text-xs font-bold transition flex items-center justify-center gap-1.5 ${
                      isPopular
                        ? "bg-emerald-500 hover:bg-emerald-400 text-slate-950"
                        : "bg-slate-800 hover:bg-slate-700 text-white border border-slate-700"
                    }`}
                  >
                    {p.code === "cert_unlock" ? <Award className="w-4 h-4" /> : <ShieldCheck className="w-4 h-4" />}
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

      {/* Why Upgrade Beyond Free Explorer Comparison Table */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-6 sm:p-8 space-y-5">
        <div>
          <span className="text-xs font-mono uppercase tracking-wider text-emerald-400">
            Side-by-Side Capability Breakdown
          </span>
          <h2 className="text-2xl font-bold text-white mt-1">
            Why Upgrade Beyond Free Explorer?
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Explorer gives you immediate access to foundational theory modules and an interactive sandbox preview. Upgrading unlocks complete multi-domain curricula, capstone challenges, and employer-verifiable credentials.
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-3 pr-4 font-semibold">Capability</th>
                <th className="py-3 px-4 font-semibold">Explorer (Free)</th>
                <th className="py-3 px-4 font-semibold text-cyan-300">Academic Track Pass</th>
                <th className="py-3 pl-4 font-semibold text-emerald-400">CyberRange Pro</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70 text-slate-300">
              {COMPARISON_ROWS.map((row) => (
                <tr key={row.feature}>
                  <td className="py-3.5 pr-4 font-medium text-white">{row.feature}</td>
                  <td className="py-3.5 px-4 text-slate-400">
                    <span className="inline-flex items-center gap-1.5">
                      <XCircle className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                      {row.explorer}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-cyan-200">{row.trackPass}</td>
                  <td className="py-3.5 pl-4 text-emerald-300 font-medium">
                    <span className="inline-flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                      {row.pro}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Flexible Credential Unlock & Partner Academy Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400">
            <Award className="w-4 h-4" />
          </div>
          <h3 className="text-base font-bold text-white">Pay-Per-Certificate Option</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            Completed a lab on Free Explorer and only need that single credential for your CV or LinkedIn? Unlock any individual earned certificate permanently for{" "}
            <span className="text-white font-semibold">
              {currency === "KES" ? "KES 450" : "$4"}
            </span>{" "}
            with no recurring subscription.
          </p>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
            <Layers className="w-4 h-4" />
          </div>
          <h3 className="text-base font-bold text-white">60-Day Single-Track Focus</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            Preparing for a specific certification or technical interview? Grab the{" "}
            <span className="text-white font-semibold">Academic Track Pass</span> (
            {currency === "KES" ? "KES 1,800" : "$15"}) for complete course access, all guided practical labs, and every certificate inside your chosen track.
          </p>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 space-y-2">
          <div className="w-9 h-9 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
            <KeyRound className="w-4 h-4" />
          </div>
          <h3 className="text-base font-bold text-white">Have an Academy Access Pass?</h3>
          <p className="text-xs text-slate-400 leading-relaxed">
            Enrolled through a university cohort or authorized partner academy? Redeem your voucher code directly to activate your sponsored track and certificates.
          </p>
          <div className="pt-1">
            <Link
              href="/enrol/claim"
              className="inline-flex items-center gap-1 text-xs font-bold text-emerald-400 hover:text-emerald-300"
            >
              Redeem Academy Pass <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </div>
      </div>
    </div>
  );
}

export default function PricingPage() {
  return (
    <Suspense fallback={<div className="p-10 text-slate-400">Loading Plans &amp; Pricing...</div>}>
      <PricingContent />
    </Suspense>
  );
}
