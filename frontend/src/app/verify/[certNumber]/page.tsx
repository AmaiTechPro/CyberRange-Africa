"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Shield,
  CheckCircle2,
  Award,
  UserCheck,
  Building2,
  Calendar,
  Hash,
  Copy,
  Check,
  ArrowLeft,
  AlertCircle,
  BookOpen,
  Sparkles,
} from "lucide-react";

interface VerificationPayload {
  valid: boolean;
  status: string;
  holder_identity_verified: boolean;
  delivery_partner?: string;
  registry_sha256: string;
  entailment: {
    summary: string;
    skills: string[];
  };
  certificate: {
    certificate_number: string;
    credential_type: string;
    course_slug?: string | null;
    recipient_name: string;
    credential_title: string;
    category: string;
    score: number;
    max_points: number;
    instructor_name: string;
    instructor_role: string;
    issuer_name: string;
    issuer_role: string;
    academy_name: string;
    issued_at?: string | null;
  };
}

export default function PublicCredentialDossierPage() {
  const params = useParams();
  const rawId = Array.isArray(params?.certNumber)
    ? params.certNumber[0]
    : params?.certNumber || "";
  const certId = decodeURIComponent(rawId).toUpperCase();

  const [data, setData] = useState<VerificationPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!certId) return;
    setLoading(true);
    fetch(`/api/v1/certificates/verify/${encodeURIComponent(certId)}`)
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok) {
          throw new Error(json?.detail || "Credential could not be verified.");
        }
        setData(json);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [certId]);

  const copyShareUrl = () => {
    if (typeof window === "undefined") return;
    navigator.clipboard.writeText(window.location.href);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const cert = data?.certificate;
  const pct =
    cert && cert.max_points > 0
      ? Math.round((cert.score / cert.max_points) * 100)
      : 100;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800/80 bg-slate-950/90 px-6 py-4">
        <div className="max-w-5xl mx-auto flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <Shield className="w-6 h-6 text-emerald-400" />
            <span className="font-bold text-base">
              CyberRange <span className="text-emerald-400">Credential Registry</span>
            </span>
          </Link>
          <Link
            href="/#verify"
            className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Verify Another ID
          </Link>
        </div>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-6 py-12">
        {loading && (
          <div className="rounded-2xl bg-slate-900 border border-slate-800 p-12 text-center text-slate-400 text-sm">
            Querying cryptographic credential ledger for{" "}
            <span className="font-mono text-white">{certId}</span>...
          </div>
        )}

        {!loading && error && (
          <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-8 text-center space-y-3">
            <AlertCircle className="w-10 h-10 text-rose-400 mx-auto" />
            <h1 className="text-xl font-bold text-white">
              Credential Verification Failed
            </h1>
            <p className="text-sm text-rose-200 max-w-md mx-auto">{error}</p>
            <Link
              href="/#verify"
              className="inline-block mt-2 bg-slate-900 hover:bg-slate-800 border border-slate-700 px-5 py-2.5 rounded-xl text-xs font-semibold text-white"
            >
              Return to Public Registry
            </Link>
          </div>
        )}

        {!loading && data && cert && (
          <div className="rounded-3xl bg-slate-900 border border-emerald-500/30 shadow-2xl overflow-hidden">
            <div className="bg-emerald-500/10 border-b border-emerald-500/20 px-6 sm:px-8 py-4 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                <span className="text-sm font-bold text-emerald-300">
                  OFFICIAL VERIFIED CREDENTIAL • {data.status}
                </span>
              </div>
              <button
                onClick={copyShareUrl}
                className="inline-flex items-center gap-1.5 text-xs font-semibold bg-slate-950/80 hover:bg-slate-900 border border-slate-700 text-slate-200 px-3.5 py-1.5 rounded-lg transition"
              >
                {copied ? (
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                ) : (
                  <Copy className="w-3.5 h-3.5" />
                )}
                {copied ? "Copied Verification URL" : "Copy Shareable Link"}
              </button>
            </div>

            <div className="p-6 sm:p-10 space-y-8">
              <div className="border-b border-slate-800 pb-8">
                <div className="flex flex-wrap items-center gap-2 text-xs text-cyan-400 font-semibold uppercase tracking-wider mb-2">
                  <Award className="w-4 h-4" />
                  <span>
                    {cert.category} • {cert.credential_type.toUpperCase()} CREDENTIAL
                  </span>
                </div>
                <h1 className="text-2xl sm:text-4xl font-extrabold text-white mb-4">
                  {cert.credential_title}
                </h1>

                <div className="inline-flex flex-wrap items-center gap-3 bg-slate-950 border border-slate-800 rounded-2xl px-5 py-3.5">
                  <UserCheck className="w-5 h-5 text-emerald-400" />
                  <div>
                    <span className="text-[11px] uppercase tracking-wider text-slate-400 block">
                      Awarded To (Verified Learner Identity)
                    </span>
                    <span className="text-lg font-bold text-white">
                      {cert.recipient_name}
                    </span>
                  </div>
                </div>
              </div>

              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800">
                  <span className="text-[11px] text-slate-400 flex items-center gap-1.5 mb-1">
                    <Building2 className="w-3.5 h-3.5 text-cyan-400" />
                    Issuing Academy
                  </span>
                  <p className="text-sm font-bold text-white">
                    {cert.academy_name}
                  </p>
                  {data.delivery_partner && (
                    <p className="text-xs text-slate-400 mt-0.5">
                      Partner: {data.delivery_partner}
                    </p>
                  )}
                </div>

                <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800">
                  <span className="text-[11px] text-slate-400 flex items-center gap-1.5 mb-1">
                    <UserCheck className="w-3.5 h-3.5 text-emerald-400" />
                    Dual Sign-Off Authority
                  </span>
                  <p className="text-sm font-bold text-white">
                    {cert.instructor_name}
                  </p>
                  <p className="text-xs text-slate-400 mt-0.5">
                    {cert.instructor_role} &amp; {cert.issuer_name} (
                    {cert.issuer_role})
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800">
                  <span className="text-[11px] text-slate-400 flex items-center gap-1.5 mb-1">
                    <Calendar className="w-3.5 h-3.5 text-amber-400" />
                    Date Issued
                  </span>
                  <p className="text-sm font-bold text-white">
                    {cert.issued_at
                      ? new Date(cert.issued_at).toLocaleDateString("en-US", {
                          year: "numeric",
                          month: "long",
                          day: "numeric",
                        })
                      : "Verified Active"}
                  </p>
                  <p className="text-xs text-emerald-400 mt-0.5">
                    Score: {cert.score}/{cert.max_points} ({pct}%)
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800">
                  <span className="text-[11px] text-slate-400 flex items-center gap-1.5 mb-1">
                    <Hash className="w-3.5 h-3.5 text-purple-400" />
                    Credential ID
                  </span>
                  <p className="text-sm font-mono font-bold text-emerald-400">
                    {cert.certificate_number}
                  </p>
                  <p className="text-[11px] text-slate-500 mt-0.5">
                    Non-Expiring Registry Record
                  </p>
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-4">
                <div className="flex items-center gap-2 text-sm font-bold text-white">
                  <BookOpen className="w-4 h-4 text-emerald-400" />
                  <span>
                    What This Credential Entails &amp; Verified Competencies
                  </span>
                </div>
                <p className="text-sm text-slate-300 leading-relaxed">
                  {data.entailment.summary}
                </p>
                <div className="flex flex-wrap gap-2 pt-1">
                  {data.entailment.skills.map((skill, i) => (
                    <span
                      key={i}
                      className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 border border-emerald-500/25 text-emerald-300"
                    >
                      <Sparkles className="w-3 h-3" />
                      {skill}
                    </span>
                  ))}
                </div>
              </div>

              <div className="text-xs text-slate-500 font-mono break-all bg-slate-950 px-4 py-3 rounded-xl border border-slate-800/80">
                SHA-256 Registry Fingerprint:{" "}
                <span className="text-slate-300">{data.registry_sha256}</span>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
