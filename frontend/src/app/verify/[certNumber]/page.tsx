"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { ShieldCheck, Award, XCircle, Calendar, UserCheck, Building2, ArrowLeft } from "lucide-react";

export default function PublicCertificateVerifyPage() {
  const params = useParams();
  const certNumber = String(params?.certNumber || "");
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!certNumber) return;
    api
      .get(`/certificates/verify/${encodeURIComponent(certNumber)}`)
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Certificate not found or invalid."))
      .finally(() => setLoading(false));
  }, [certNumber]);

  const cert = data?.certificate;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 px-6 py-12">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <Link href="/" className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-emerald-400">
            <ArrowLeft className="w-4 h-4" /> CyberRange Learning Center
          </Link>
          <span className="text-xs font-mono text-slate-500">OFFICIAL CREDENTIAL REGISTRY</span>
        </div>

        {loading ? (
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-12 text-center text-slate-400">
            Verifying credential signature...
          </div>
        ) : error || !cert ? (
          <div className="bg-slate-900 border border-rose-500/40 rounded-2xl p-10 text-center">
            <XCircle className="w-12 h-12 text-rose-400 mx-auto mb-3" />
            <h1 className="text-xl font-bold text-white mb-2">Invalid or Unregistered Credential</h1>
            <p className="text-sm text-slate-400">{error}</p>
          </div>
        ) : (
          <div className="bg-slate-900 border border-emerald-500/40 rounded-2xl overflow-hidden shadow-2xl">
            <div className="bg-emerald-500/10 border-b border-emerald-500/30 px-8 py-5 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <ShieldCheck className="w-7 h-7 text-emerald-400" />
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-emerald-400">
                    Verified Authentic Credential
                  </div>
                  <div className="font-mono text-sm text-white">{cert.certificate_number}</div>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 text-xs font-bold uppercase">
                {cert.credential_type}
              </span>
            </div>

            <div className="p-8 space-y-6">
              <div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mb-1">Awarded To</div>
                <div className="text-3xl font-bold text-white">{cert.recipient_name}</div>
              </div>

              <div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mb-1">Credential Earned</div>
                <div className="text-xl font-bold text-emerald-400 flex items-center gap-2">
                  <Award className="w-5 h-5 shrink-0" /> {cert.credential_title}
                </div>
              </div>

              <div className="grid sm:grid-cols-3 gap-4 pt-4 border-t border-slate-800">
                <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4">
                  <div className="text-xs text-slate-400 flex items-center gap-1.5 mb-1">
                    <Building2 className="w-3.5 h-3.5 text-emerald-400" /> Issuing Academy
                  </div>
                  <div className="font-bold text-sm text-white">{cert.academy_name}</div>
                </div>

                <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4">
                  <div className="text-xs text-slate-400 flex items-center gap-1.5 mb-1">
                    <UserCheck className="w-3.5 h-3.5 text-emerald-400" /> Dual Institutional Sign-Off
                  </div>
                  <div className="font-bold text-sm text-white">
                    {cert.instructor_name || "Prof. Brian David Amai"}
                  </div>
                  <div className="text-xs text-emerald-400 mb-1.5">
                    {(cert.instructor_role || "Instructor").replace(/^Lead Instructor$/i, "Instructor")}
                  </div>
                  <div className="text-[11px] text-slate-300 border-t border-slate-800 pt-1">
                    {(cert.issuer_name || "Academic Director").replace(/^Office of the Academic Director$/i, "Academic Director")}
                  </div>
                </div>

                <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4">
                  <div className="text-xs text-slate-400 flex items-center gap-1.5 mb-1">
                    <Calendar className="w-3.5 h-3.5 text-emerald-400" /> Date Issued & Score
                  </div>
                  <div className="font-bold text-sm text-white">
                    {new Date(cert.issued_at).toLocaleDateString("en-US", {
                      year: "numeric",
                      month: "short",
                      day: "numeric",
                    })}
                  </div>
                  <div className="text-xs text-amber-400 font-mono">
                    Score: {cert.score}/{cert.max_points} pts
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
