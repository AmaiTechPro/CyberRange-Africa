"use client";

import React, { useState } from "react";
import { Award, FileDown, ExternalLink, Check, Copy, X, ShieldCheck, Share2 } from "lucide-react";
import { AcademyLogo } from "@/components/AcademyLogo";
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
  issuer_name: string;
  issuer_role: string;
  academy_name: string;
  issued_at: string;
}

export function CertificateModal({
  cert,
  onClose,
}: {
  cert: CertificateData;
  onClose: () => void;
}) {
  const [copied, setCopied] = useState(false);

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
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              aria-label="Close"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="p-6 md:p-8 bg-slate-950">
          <div className="relative rounded-xl border-2 border-emerald-500/70 bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-8 md:p-12 text-center shadow-inner">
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
                <div className="text-sm font-bold text-white">{formattedDate}</div>
                <div className="text-xs text-slate-400 border-t border-slate-700 pt-1 mt-1">Date Issued</div>
                <div className="mt-2 font-mono text-[11px] text-emerald-400">ID: {cert.certificate_number}</div>
              </div>

              <div className="flex flex-col items-center justify-center">
                <div className="w-20 h-20 rounded-full border-2 border-amber-400/70 bg-emerald-500/10 flex flex-col items-center justify-center">
                  <ShieldCheck className="w-6 h-6 text-amber-400 mb-0.5" />
                  <span className="text-[10px] font-bold tracking-wider text-emerald-300">VERIFIED</span>
                </div>
              </div>

              <div className="sm:text-right">
                <svg
                  viewBox="0 0 220 48"
                  className="h-11 w-44 sm:ml-auto mb-1 text-slate-100"
                  fill="none"
                  xmlns="http://www.w3.org/2000/svg"
                  aria-label="Director Signature"
                >
                  <path
                    d="M14 38 C20 12, 34 8, 30 22 C26 30, 18 28, 34 26 C44 25, 42 36, 26 38 C46 34, 58 14, 64 28 C68 36, 76 20, 82 30 C88 38, 96 16, 104 28 C110 36, 118 24, 126 30 C136 36, 148 14, 156 28 C162 36, 174 22, 188 28 C196 31, 204 26, 210 24"
                    stroke="currentColor"
                    strokeWidth="2.3"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <path
                    d="M12 43 Q110 39 208 42"
                    stroke="#10B981"
                    strokeWidth="1.4"
                    strokeLinecap="round"
                  />
                </svg>
                <div className="text-sm text-white font-bold">{cert.issuer_name}</div>
                <div className="text-xs text-emerald-400 font-medium">
                  {cert.issuer_role}, {cert.academy_name}
                </div>
              </div>
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
            <span>Public Verification Registry URL:</span>
            <a
              href={`/verify/${cert.certificate_number}`}
              target="_blank"
              rel="noreferrer"
              className="text-emerald-400 hover:underline font-mono inline-flex items-center gap-1"
            >
              {verifyUrl} <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
