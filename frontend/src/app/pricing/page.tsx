"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { CheckCircle2, Cpu, ShieldCheck, Sparkles, Award } from "lucide-react";

function PricingContent() {
  const searchParams = useSearchParams();
  const refParam = searchParams?.get("reference");
  const [plans, setPlans] = useState<any[]>([]);
  const [entitlement, setEntitlement] = useState<any>(null);
  const [currency, setCurrency] = useState<"KES" | "USD">("KES");
  const [processingCode, setProcessingCode] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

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
    setProcessingCode(code);
    setBanner(null);
    try {
      const res = await api.post("/billing/initialize", {
        product_code: code,
        currency,
      });
      if (res.data?.message) {
        setBanner(res.data.message);
        await loadBilling();
      } else if (res.data?.authorization_url) {
        window.location.href = res.data.authorization_url;
      }
    } catch (e: any) {
      setBanner(e?.response?.data?.detail || "Unable to start checkout.");
    } finally {
      setProcessingCode(null);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-10 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold uppercase mb-2">
            <Sparkles className="w-3.5 h-3.5" /> Hybrid Access &amp; Credentials
          </div>
          <h1 className="text-3xl font-bold text-white">Plans, Lab Compute &amp; Credential Passes</h1>
          <p className="text-sm text-slate-400 mt-1">
            Start free with 15 minutes of monthly lab compute to test labs, unlock single certificates on demand, or go Pro for unlimited tracks.
          </p>
        </div>

        <div className="inline-flex rounded-xl bg-slate-900 border border-slate-800 p-1 text-xs font-bold">
          <button
            onClick={() => setCurrency("KES")}
            className={`px-3.5 py-1.5 rounded-lg transition ${
              currency === "KES" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
            }`}
          >
            KES (M-Pesa / Card)
          </button>
          <button
            onClick={() => setCurrency("USD")}
            className={`px-3.5 py-1.5 rounded-lg transition ${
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

      {entitlement && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-wrap items-center justify-between gap-6">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs text-slate-400 uppercase font-semibold">Active Plan &amp; Monthly Lab Compute</div>
              <div className="text-lg font-bold text-white">{entitlement.tier_name}</div>
            </div>
          </div>

          <div className="flex items-center gap-6 text-sm">
            <div>
              <div className="text-xs text-slate-400">Used This Month</div>
              <div className="font-mono font-bold text-amber-400">{entitlement.used_minutes} mins</div>
            </div>
            <div>
              <div className="text-xs text-slate-400">Monthly Allowance</div>
              <div className="font-mono font-bold text-emerald-400">
                {entitlement.is_unlimited ? "Unlimited (Staff)" : `${entitlement.quota_minutes} mins`}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-400">Remaining</div>
              <div className="font-mono font-bold text-white">
                {entitlement.is_unlimited ? "∞" : `${entitlement.remaining_minutes} mins`}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {plans.map((p) => {
          const isCurrent = entitlement?.effective_tier === p.code;
          const isPopular = p.code === "pro_monthly";
          const priceLabel =
            p.code === "explorer"
              ? "Free"
              : currency === "KES"
              ? `KES ${Number(p.kes).toLocaleString()}`
              : `$${p.usd}`;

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
                      MOST POPULAR
                    </span>
                  )}
                </div>
                <h2 className="text-xl font-bold text-white mb-2">{p.name}</h2>
                <div className="text-3xl font-extrabold text-white mb-5">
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
                <div className="w-full py-2.5 rounded-xl bg-slate-800 text-center text-xs font-bold text-slate-300">
                  {isCurrent ? "Current Default Tier" : "Included Free"}
                </div>
              ) : (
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
                    ? "Initializing Paystack..."
                    : isCurrent
                    ? "Extend / Renew Plan"
                    : `Select ${p.name.split("(")[0].trim()}`}
                </button>
              )}
            </div>
          );
        })}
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
