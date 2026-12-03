"use client";

import React, { useState } from "react";
import { Award, FileDown, ExternalLink, Check, Copy, X, ShieldCheck, Share2, Lock, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { AcademyLogo } from "@/components/AcademyLogo";
import { DirectorSignature } from "@/components/DirectorSignature";
import { InstructorSignature } from "@/components/InstructorSignature";
import { downloadCertificatePDF } from "@/lib/pdfGenerator";

export interface CertificateData {
  id: string;
  certificate_number: string;
  credential_type: string;
  recipient_name: string;
  credential_title: string;
  category: string;
  score: number;
  max_points: number;
  instructor_name?: string;
  instructor_role?: string;
  issuer_name: string;
  issuer_role: string;
  academy_name: string;
  issued_at: string;
  is_unlocked?: boolean;
}

export function CertificateModal({
  cert,
  onClose,
}: {
  cert: CertificateData;
  onClose: () => void;
}) {
  const [copied, setCopied] = useState(false);
  const [unlocking, setUnlocking] = useState(false);
  const isUnlocked = cert.is_unlocked !== false;

  const handleUnlockCertificate = async () => {
    setUnlocking(true);
    try {
      const res = await api.post("/billing/initialize", {
        product_code: "cert_unlock",
        currency: "KES",
        certificate_id: cert.id,
      });
      if (res.data?.authorization_url) {
        window.location.href = res.data.authorization_url;
      }
    } catch {
      window.location.href = "/pricing";
    } finally {
      setUnlocking(false);
    }
  };

  const origin = typeof window !== "undefined" ? window.location.origin : "";
  const verifyUrl = `${origin}/verify/${cert.certificate_number}`;

  const issuedDateObj = cert.issued_at ? new Date(cert.issued_at) : new Date();
  const formattedDate = issuedDateObj.toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  const handleCopyLink = () => {
    navigator.clipboard.writeText(verifyUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleLinkedInShare = () => {
    const issueYear = issuedDateObj.getFullYear();
    const issueMonth = issuedDateObj.getMonth() + 1;
    const params = new URLSearchParams({
      startTask: "CERTIFICATION_NAME",
      name: `${cert.credential_title} (${cert.academy_name})`,
      organizationName: cert.academy_name,
      issueYear: String(issueYear),
      issueMonth: String(issueMonth),
      certUrl: verifyUrl,
      certId: cert.certificate_number,
    });
    window.open(`https://www.linkedin.com/profile/add?${params.toString()}`, "_blank", "noopener,noreferrer");
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="max-w-4xl w-full bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl overflow-hidden my-6">
        <div className="px-6 py-4 bg-slate-950 border-b border-slate-800 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Award className="w-5 h-5 text-amber-400" />
            <span className="font-bold text-white text-sm">Official Verifiable Credential</span>
            <span className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-mono text-xs">
              {cert.certificate_number}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {isUnlocked ? (
              <>
                <button
                  onClick={() => downloadCertificatePDF(cert, verifyUrl)}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition"
                >
                  <FileDown className="w-3.5 h-3.5" /> Download PDF
                </button>
                <button
                  onClick={handleLinkedInShare}
                  className="px-3.5 py-1.5 rounded-lg bg-[#0A66C2] hover:bg-[#004182] text-white font-semibold text-xs flex items-center gap-1.5 transition"
                >
                  <Share2 className="w-3.5 h-3.5" /> Add to LinkedIn
                </button>
                <button
                  onClick={handleCopyLink}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-emerald-300 font-semibold text-xs flex items-center gap-1.5 transition"
                >
                  {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                  {copied ? "Copied!" : "Copy Verify URL"}
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={handleUnlockCertificate}
                  disabled={unlocking}
                  className="px-3.5 py-1.5 rounded-lg bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition"
                >
                  <Lock className="w-3.5 h-3.5" /> {unlocking ? "Preparing Checkout..." : "Unlock Official PDF — KES 450 ($4)"}
                </button>
                <a
                  href="/pricing"
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/30 font-semibold text-xs flex items-center gap-1.5 transition"
                >
                  <Sparkles className="w-3.5 h-3.5" /> Go Pro (All Certs)
                </a>
              </>
            )}
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              aria-label="Close"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div
          className={`p-6 md:p-8 bg-slate-950 ${!isUnlocked ? "select-none" : ""}`}
          onContextMenu={(e) => {
            if (!isUnlocked) e.preventDefault();
          }}
        >
          <div className="relative overflow-hidden rounded-xl border-2 border-emerald-500/70 bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-8 md:p-12 text-center shadow-inner">
            {!isUnlocked && (
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 z-20 flex flex-col items-center justify-center gap-12 overflow-hidden opacity-25 -rotate-12"
              >
                {Array.from({ length: 5 }).map((_, idx) => (
                  <div
                    key={idx}
                    className="whitespace-nowrap font-mono text-xl md:text-2xl font-black tracking-[0.25em] text-amber-400 uppercase"
                  >
                    UNOFFICIAL PREVIEW • PAY TO UNLOCK OFFICIAL CREDENTIAL • NOT FOR VERIFICATION
                  </div>
                ))}
              </div>
            )}
            <div className="flex flex-col items-center justify-center mb-4">
              <AcademyLogo size={46} />
              <div className="mt-2 inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold uppercase tracking-widest">
                {cert.academy_name}
              </div>
            </div>

            <h2 className="text-3xl md:text-4xl font-serif font-bold text-white tracking-tight mb-2">
              Certificate of Completion
            </h2>
            <p className="text-sm italic text-slate-400 mb-6">This is to certify that</p>

            <div className="text-2xl md:text-4xl font-serif font-bold text-emerald-400 border-b border-emerald-500/30 pb-3 max-w-xl mx-auto mb-6">
              {cert.recipient_name}
            </div>

            <p className="text-sm text-slate-300 mb-2">
              {cert.credential_type === "course"
                ? "has successfully completed all curriculum modules and practical assessments for"
                : "has successfully completed and passed the live practical lab assessment"}
            </p>
            <h3 className="text-xl md:text-2xl font-bold text-white mb-4">{cert.credential_title}</h3>

            <div className="inline-flex items-center gap-3 px-4 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 font-mono text-xs font-semibold mb-10">
              <span>TRACK: {cert.category.toUpperCase()}</span>
              <span>•</span>
              <span>
                SCORE: {cert.score}/{cert.max_points} PTS
              </span>
            </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 items-end pt-6 border-t border-slate-800/80 text-left">
                <div>
                  <InstructorSignature
                    name={cert.instructor_name || "Prof. Brian David Amai"}
                    className="h-12 w-48 mb-1 text-slate-100"
                  />
                  <div className="text-sm font-bold text-white">{cert.instructor_name || "Prof. Brian David Amai"}</div>
                  <div className="text-xs text-emerald-400 font-medium">{cert.instructor_role || "Lead Instructor"}</div>
                  <div className="mt-2 font-mono text-[10px] text-slate-400">
                    Issued {formattedDate} · ID: <span className="text-emerald-400">{cert.certificate_number}</span>
                  </div>
                </div>
                <div className="flex flex-col items-center justify-center">
                  <div
                    className={`w-20 h-20 rounded-full border-2 flex flex-col items-center justify-center ${
                      isUnlocked
                        ? "border-amber-400/70 bg-emerald-500/10"
                        : "border-slate-600 bg-slate-800/60"
                    }`}
                  >
                    {isUnlocked ? (
                      <>
                        <ShieldCheck className="w-6 h-6 text-amber-400 mb-0.5" />
                        <span className="text-[10px] font-bold tracking-wider text-emerald-300">VERIFIED</span>
                      </>
                    ) : (
                      <>
                        <Lock className="w-5 h-5 text-amber-400 mb-0.5" />
                        <span className="text-[9px] font-bold tracking-wider text-amber-300 text-center leading-tight">
                          PREVIEW<br />ONLY
                        </span>
                      </>
                    )}
                  </div>
                </div>
                <div className="sm:text-right">
                  <DirectorSignature className="h-12 w-48 sm:ml-auto mb-1 text-slate-100" />
                  <div className="text-sm text-white font-bold">{cert.issuer_name || "Office of the Academic Director"}</div>
                  <div className="text-xs text-emerald-400 font-medium">{cert.academy_name || "CyberRange Learning Center"}</div>
                </div>
              </div>
          </div>

          <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
            <span>Public Verification Registry URL:</span>
            {isUnlocked ? (
              <a
                href={`/verify/${cert.certificate_number}`}
                target="_blank"
                rel="noreferrer"
                className="text-emerald-400 hover:underline font-mono inline-flex items-center gap-1"
              >
                {verifyUrl} <ExternalLink className="w-3 h-3" />
              </a>
            ) : (
              <span className="text-amber-400/90 font-mono inline-flex items-center gap-1.5">
                <Lock className="w-3 h-3" /> Locked until official credential unlock (Registry inactive)
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
