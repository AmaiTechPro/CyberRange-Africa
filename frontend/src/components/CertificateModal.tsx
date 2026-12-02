"use client";

import React, { useRef, useState } from "react";
import { Award, Download, ExternalLink, Check, Copy, X, ShieldCheck, Share2 } from "lucide-react";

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
  const printAreaRef = useRef<HTMLDivElement>(null);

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

  const handleDownloadPNG = () => {
    const canvas = document.createElement("canvas");
    canvas.width = 1600;
    canvas.height = 1130;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Background gradient
    const bg = ctx.createLinearGradient(0, 0, 1600, 1130);
    bg.addColorStop(0, "#020617");
    bg.addColorStop(0.5, "#0f172a");
    bg.addColorStop(1, "#020617");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 1600, 1130);

    // Subtle grid pattern
    ctx.strokeStyle = "rgba(16, 185, 129, 0.05)";
    ctx.lineWidth = 1;
    for (let x = 0; x <= 1600; x += 40) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, 1130);
      ctx.stroke();
    }
    for (let y = 0; y <= 1130; y += 40) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(1600, y);
      ctx.stroke();
    }

    // Outer & Inner Emerald/Gold Borders
    ctx.strokeStyle = "#10b981";
    ctx.lineWidth = 6;
    ctx.strokeRect(42, 42, 1516, 1046);

    ctx.strokeStyle = "rgba(251, 191, 36, 0.45)";
    ctx.lineWidth = 2;
    ctx.strokeRect(58, 58, 1484, 1014);

    // Academy Header
    ctx.fillStyle = "#10b981";
    ctx.font = "bold 24px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(cert.academy_name.toUpperCase(), 800, 140);

    ctx.fillStyle = "#94a3b8";
    ctx.font = "600 16px monospace";
    ctx.fillText("GLOBAL PRACTICAL NETWORKING & CYBERSECURITY CREDENTIAL", 800, 175);

    // Certificate Title
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 56px Georgia, serif";
    ctx.fillText("Certificate of Completion", 800, 270);

    ctx.fillStyle = "#94a3b8";
    ctx.font = "italic 24px Georgia, serif";
    ctx.fillText("This is to certify that", 800, 345);

    // Recipient Name
    ctx.fillStyle = "#34d399";
    ctx.font = "bold 62px Georgia, serif";
    ctx.fillText(cert.recipient_name, 800, 435);

    // Divider line under name
    ctx.strokeStyle = "rgba(52, 211, 153, 0.4)";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(360, 465);
    ctx.lineTo(1240, 465);
    ctx.stroke();

    ctx.fillStyle = "#cbd5e1";
    ctx.font = "24px sans-serif";
    const typeLabel = cert.credential_type === "course" ? "completed the comprehensive course" : "successfully completed and passed the practical hands-on lab";
    ctx.fillText(typeLabel, 800, 525);

    // Course / Lab Title
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 36px sans-serif";
    ctx.fillText(cert.credential_title, 800, 595);

    // Track & Score Pill
    ctx.fillStyle = "#fbbf24";
    ctx.font = "bold 20px monospace";
    ctx.fillText(
      `TRACK: ${cert.category.toUpperCase()}   •   VERIFIED SCORE: ${cert.score}/${cert.max_points} PTS`,
      800,
      655
    );

    // Bottom Left: Date Issued & Verification ID
    ctx.textAlign = "left";
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 24px sans-serif";
    ctx.fillText(formattedDate, 140, 860);
    ctx.strokeStyle = "#475569";
    ctx.beginPath();
    ctx.moveTo(140, 875);
    ctx.lineTo(520, 875);
    ctx.stroke();
    ctx.fillStyle = "#94a3b8";
    ctx.font = "18px sans-serif";
    ctx.fillText("Date Issued", 140, 908);

    ctx.fillStyle = "#10b981";
    ctx.font = "bold 18px monospace";
    ctx.fillText(`Credential ID: ${cert.certificate_number}`, 140, 965);
    ctx.fillStyle = "#64748b";
    ctx.font = "15px monospace";
    ctx.fillText(`Verify at: ${verifyUrl}`, 140, 995);

    // Center Seal
    ctx.beginPath();
    ctx.arc(800, 880, 68, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(16, 185, 129, 0.14)";
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = "#fbbf24";
    ctx.stroke();

    ctx.textAlign = "center";
    ctx.fillStyle = "#fbbf24";
    ctx.font = "bold 16px sans-serif";
    ctx.fillText("VERIFIED", 800, 875);
    ctx.fillStyle = "#34d399";
    ctx.font = "bold 14px monospace";
    ctx.fillText("OFFICIAL SEAL", 800, 898);

    // Bottom Right: Issuer Signature (Brian David Amai — Founder & Director)
    ctx.textAlign = "right";
    ctx.fillStyle = "#f8fafc";
    ctx.font = "italic bold 32px Georgia, serif";
    ctx.fillText(cert.issuer_name, 1460, 855);

    ctx.strokeStyle = "#475569";
    ctx.beginPath();
    ctx.moveTo(1040, 875);
    ctx.lineTo(1460, 875);
    ctx.stroke();

    ctx.fillStyle = "#e2e8f0";
    ctx.font = "bold 19px sans-serif";
    ctx.fillText(cert.issuer_name, 1460, 908);
    ctx.fillStyle = "#10b981";
    ctx.font = "600 17px sans-serif";
    ctx.fillText(`${cert.issuer_role}, ${cert.academy_name}`, 1460, 936);

    const link = document.createElement("a");
    link.download = `${cert.certificate_number}-${cert.recipient_name.replace(/\s+/g, "_")}.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
  };

  const handlePrintPDF = () => {
    window.print();
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="max-w-4xl w-full bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl overflow-hidden my-6">
        {/* Top Action Bar */}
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
              onClick={handleDownloadPNG}
              className="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition"
            >
              <Download className="w-3.5 h-3.5" /> Download PNG
            </button>
            <button
              onClick={handlePrintPDF}
              className="px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs flex items-center gap-1.5 transition"
            >
              Print / Save PDF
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

        {/* Certificate Preview Card */}
        <div className="p-6 md:p-8 bg-slate-950">
          <div
            ref={printAreaRef}
            className="relative rounded-xl border-2 border-emerald-500/70 bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-8 md:p-12 text-center shadow-inner"
          >
            <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold uppercase tracking-widest mb-4">
              <ShieldCheck className="w-4 h-4" /> {cert.academy_name}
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
                <div className="font-serif italic text-xl font-bold text-white">{cert.issuer_name}</div>
                <div className="text-xs text-slate-300 font-semibold border-t border-slate-700 pt-1 mt-1">
                  {cert.issuer_name}
                </div>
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
