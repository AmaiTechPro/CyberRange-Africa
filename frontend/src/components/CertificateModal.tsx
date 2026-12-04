"use client";

import React, { useEffect, useState } from "react";
import QRCode from "qrcode";
import {
  Award,
  FileDown,
  ExternalLink,
  Check,
  Copy,
  X,
  ShieldCheck,
  Share2,
  Lock,
  Sparkles,
  ChevronRight,
  Calendar,
  User as UserIcon,
  GraduationCap,
} from "lucide-react";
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
  const [qrSrc, setQrSrc] = useState<string>("");
  const isUnlocked = cert.is_unlocked !== false;

  const origin = typeof window !== "undefined" ? window.location.origin : "";
  const verifyUrl = `${origin}/verify/${cert.certificate_number}`;

  useEffect(() => {
    if (!isUnlocked || !verifyUrl) return;
    QRCode.toDataURL(verifyUrl, {
      margin: 1,
      width: 140,
      color: { dark: "#020617", light: "#ffffff" },
    })
      .then(setQrSrc)
      .catch(() => {});
  }, [isUnlocked, verifyUrl]);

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

  const issuedDateObj = cert.issued_at ? new Date(cert.issued_at) : new Date();
  const formattedDate = issuedDateObj.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });

  const handleCopyLink = () => {
    navigator.clipboard.writeText(verifyUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleLinkedInShare = () => {
    const params = new URLSearchParams({
      startTask: "CERTIFICATION_NAME",
      name: `${cert.credential_title} (${cert.academy_name})`,
      organizationName: cert.academy_name,
      issueYear: String(issuedDateObj.getFullYear()),
      issueMonth: String(issuedDateObj.getMonth() + 1),
      certUrl: verifyUrl,
      certId: cert.certificate_number,
    });
    window.open(`https://www.linkedin.com/profile/add?${params.toString()}`, "_blank", "noopener,noreferrer");
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/90 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5 overflow-y-auto">
      <div className="max-w-6xl w-full bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl overflow-hidden my-4">
        <div className="px-5 py-3.5 bg-slate-950 border-b border-slate-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 truncate">
            <span>Profile</span>
            <ChevronRight className="w-3.5 h-3.5 shrink-0" />
            <span>Badges &amp; Certificates</span>
            <ChevronRight className="w-3.5 h-3.5 shrink-0" />
            <span className="text-slate-100 font-semibold truncate">{cert.credential_title}</span>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 shrink-0"
            aria-label="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12">
          <div
            className={`lg:col-span-8 p-5 sm:p-7 bg-slate-950 border-b lg:border-b-0 lg:border-r border-slate-800 ${
              !isUnlocked ? "select-none" : ""
            }`}
            onContextMenu={(e) => {
              if (!isUnlocked) e.preventDefault();
            }}
          >
            <div className="relative overflow-hidden rounded-xl border-2 border-emerald-500/70 bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-6 sm:p-10 text-center shadow-inner">
              {!isUnlocked && (
                <div
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 z-20 flex flex-col items-center justify-center gap-10 overflow-hidden opacity-25 -rotate-12"
                >
                  {Array.from({ length: 5 }).map((_, idx) => (
                    <div
                      key={idx}
                      className="whitespace-nowrap font-mono text-lg sm:text-xl font-black tracking-[0.22em] text-amber-400 uppercase"
                    >
                      UNOFFICIAL PREVIEW • PAY TO UNLOCK OFFICIAL CREDENTIAL • NOT FOR VERIFICATION
                    </div>
                  ))}
                </div>
              )}

              <div className="flex flex-col items-center justify-center mb-3">
                <AcademyLogo size={42} />
                <div className="mt-2 inline-flex items-center gap-2 px-3 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-[11px] font-bold uppercase tracking-widest">
                  {cert.academy_name}
                </div>
              </div>

              <h2 className="text-2xl sm:text-3xl font-serif font-bold text-white tracking-tight mb-1.5">
                Certificate of Completion
              </h2>
              <p className="text-xs sm:text-sm italic text-slate-400 mb-5">This certificate is awarded to</p>

              <div className="text-2xl sm:text-3xl font-serif font-bold text-emerald-400 border-b border-emerald-500/30 pb-2.5 max-w-lg mx-auto mb-5">
                {cert.recipient_name}
              </div>

              <p className="text-xs sm:text-sm text-slate-300 mb-1.5">
                {cert.credential_type === "course"
                  ? "for successfully completing all curriculum modules and practical assessments in"
                  : "for successfully completing and passing the live practical hands-on lab assessment"}
              </p>
              <h3 className="text-lg sm:text-xl font-bold text-white mb-4">{cert.credential_title}</h3>

              <div className="inline-flex items-center gap-2.5 px-3.5 py-1 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 font-mono text-[11px] font-semibold mb-8">
                <span>TRACK: {cert.category.toUpperCase()}</span>
                <span>•</span>
                <span>
                  SCORE: {cert.score}/{cert.max_points} PTS
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-5 items-end pt-5 border-t border-slate-800/80 text-left">
                <div>
                  <InstructorSignature
                    name={cert.instructor_name || "Prof. Brian David Amai"}
                    className="h-11 w-44 mb-1 text-slate-100"
                  />
                  <div className="text-xs sm:text-sm font-bold text-white">
                    {cert.instructor_name || "Prof. Brian David Amai"}
                  </div>
                  <div className="text-[11px] text-emerald-400 font-medium">
                    {cert.instructor_role || "Lead Instructor"}
                  </div>
                  <div className="mt-1.5 font-mono text-[10px] text-slate-400">
                    ID: <span className="text-emerald-400">{cert.certificate_number}</span>
                  </div>
                </div>

                <div className="flex flex-col items-center justify-center">
                  {isUnlocked && qrSrc ? (
                    <div className="flex flex-col items-center">
                      <div className="p-1.5 rounded-lg bg-white border border-amber-400/80 shadow">
                        <img src={qrSrc} alt="Verification QR Code" className="w-16 h-16 block" />
                      </div>
                      <span className="mt-1 font-mono text-[9px] text-slate-400 tracking-wider">SCAN TO VERIFY</span>
                    </div>
                  ) : (
                    <div className="w-18 h-18 p-3 rounded-full border-2 border-slate-600 bg-slate-800/60 flex flex-col items-center justify-center">
                      <Lock className="w-4 h-4 text-amber-400 mb-0.5" />
                      <span className="text-[9px] font-bold tracking-wider text-amber-300 text-center leading-tight">
                        PREVIEW
                        <br />
                        ONLY
                      </span>
                    </div>
                  )}
                </div>

                <div className="sm:text-right">
                  <DirectorSignature className="h-11 w-44 sm:ml-auto mb-1 text-slate-100" />
                  <div className="text-xs sm:text-sm text-white font-bold">
                    {cert.issuer_name || "Office of the Academic Director"}
                  </div>
                  <div className="text-[11px] text-emerald-400 font-medium">
                    {cert.academy_name || "CyberRange Learning Center"}
                  </div>
                  <div className="mt-1.5 font-mono text-[10px] text-slate-400">{formattedDate}</div>
                </div>
              </div>
            </div>
          </div>

          <aside className="lg:col-span-4 p-6 bg-slate-900 flex flex-col justify-between gap-6">
            <div className="space-y-5">
              <div className="grid grid-cols-3 gap-3 pb-4 border-b border-slate-800">
                <div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-1">
                    <UserIcon className="w-3 h-3 text-emerald-400" /> Completed by
                  </div>
                  <div className="text-xs font-bold text-white mt-1 leading-snug">{cert.recipient_name}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-1">
                    <Calendar className="w-3 h-3 text-emerald-400" /> Issue Date
                  </div>
                  <div className="text-xs font-bold text-white mt-1">{formattedDate}</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-1">
                    <Award className="w-3 h-3 text-amber-400" /> Mastery
                  </div>
                  <div className="text-xs font-bold text-amber-300 mt-1">
                    {cert.score}/{cert.max_points} pts
                  </div>
                </div>
              </div>

              <div>
                <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-1.5">
                  About Assessment
                </div>
                <h4 className="text-sm font-bold text-white leading-snug">{cert.credential_title}</h4>
                <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                  Validates hands-on command-line configuration, live topology troubleshooting, and automated rubric verification in the{" "}
                  <span className="text-slate-200 font-semibold uppercase">{cert.category}</span> domain.
                </p>
              </div>

              <div className="pt-3 border-t border-slate-800">
                <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-2">Instructor</div>
                <div className="flex items-center gap-2.5">
                  <div className="w-8 h-8 rounded-full bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-300">
                    <GraduationCap className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-white">
                      {cert.instructor_name || "Prof. Brian David Amai"}
                    </div>
                    <div className="text-[11px] text-slate-400">{cert.instructor_role || "Lead Instructor"}</div>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800">
                <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-1">
                  Public Verification Registry
                </div>
                {isUnlocked ? (
                  <a
                    href={`/verify/${cert.certificate_number}`}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs text-emerald-400 hover:underline font-mono inline-flex items-center gap-1 break-all"
                  >
                    {verifyUrl} <ExternalLink className="w-3 h-3 shrink-0" />
                  </a>
                ) : (
                  <p className="text-xs text-amber-400/90 flex items-center gap-1.5">
                    <Lock className="w-3.5 h-3.5 shrink-0" /> Unlock credential to activate public registry ID &amp; QR code.
                  </p>
                )}
              </div>
            </div>

            <div className="space-y-2.5 pt-4 border-t border-slate-800">
              {isUnlocked ? (
                <>
                  <button
                    onClick={() => downloadCertificatePDF(cert, verifyUrl)}
                    className="w-full py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center justify-center gap-2 transition"
                  >
                    <FileDown className="w-4 h-4" /> Download Official PDF
                  </button>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      onClick={handleLinkedInShare}
                      className="py-2 px-3 rounded-xl bg-[#0A66C2] hover:bg-[#004182] text-white font-semibold text-xs flex items-center justify-center gap-1.5 transition"
                    >
                      <Share2 className="w-3.5 h-3.5" /> LinkedIn
                    </button>
                    <button
                      onClick={handleCopyLink}
                      className="py-2 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-emerald-300 font-semibold text-xs flex items-center justify-center gap-1.5 transition"
                    >
                      {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                      {copied ? "Copied!" : "Copy URL"}
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <button
                    onClick={handleUnlockCertificate}
                    disabled={unlocking}
                    className="w-full py-2.5 px-4 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold text-xs flex items-center justify-center gap-2 transition"
                  >
                    <Lock className="w-4 h-4" />{" "}
                    {unlocking ? "Preparing Checkout..." : "Unlock Official PDF — KES 450 ($4)"}
                  </button>
                  <a
                    href="/pricing"
                    className="w-full py-2 px-4 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-300 hover:bg-emerald-500/25 font-semibold text-xs flex items-center justify-center gap-1.5 transition"
                  >
                    <Sparkles className="w-3.5 h-3.5" /> Go Pro (Unlock All Certificates)
                  </a>
                </>
              )}
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}
