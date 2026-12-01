// frontend/src/app/lab/[sessionId]/page.tsx
"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import { api } from "@/lib/api";
import { CheckCircle, Square, Award } from "lucide-react";

const TerminalEmulator = dynamic(() => import("@/components/TerminalEmulator"), { ssr: false });

export default function ActiveLabWorkspace() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const router = useRouter();
  const [session, setSession] = useState<any>(null);
  const [template, setTemplate] = useState<any>(null);
  const [grading, setGrading] = useState(false);

  useEffect(() => {
    api.get(`/labs/sessions/${sessionId}`).then(async (res) => {
      setSession(res.data);
      const tpls = await api.get("/labs/templates");
      const found = tpls.data.find((t: any) => t.id === res.data.template_id);
      setTemplate(found);
    });
  }, [sessionId]);

  const handleGrade = async () => {
    setGrading(true);
    try {
      const { data } = await api.post(`/labs/sessions/${sessionId}/grade`);
      setSession(data);
    } finally {
      setGrading(false);
    }
  };

  const handleStop = async () => {
    await api.post(`/labs/sessions/${sessionId}/stop`);
    router.push("/dashboard/student");
  };

  if (!session || !template) return <div className="p-10 text-slate-400">Loading isolated lab environment...</div>;

  return (
    <div className="h-screen flex flex-col bg-slate-950">
      {/* Top Control Bar */}
      <div className="h-14 border-b border-slate-800 px-6 flex items-center justify-between bg-slate-900">
        <div className="flex items-center gap-3">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
          <span className="font-bold">{template.title}</span>
          <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">Score: {session.score}/{template.max_points}</span>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleGrade}
            disabled={grading}
            className="px-4 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm flex items-center gap-1.5"
          >
            <CheckCircle className="w-4 h-4" />
            {grading ? "Verifying..." : "Submit & Grade"}
          </button>
          <button
            onClick={handleStop}
            className="px-4 py-1.5 rounded-lg bg-red-500/20 hover:bg-red-500/30 border border-red-500/40 text-red-300 text-sm font-semibold flex items-center gap-1.5"
          >
            <Square className="w-4 h-4" /> Terminate Lab
          </button>
        </div>
      </div>

      {/* Split Screen: Instructions & Terminal */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
        <div className="lg:col-span-4 border-r border-slate-800 p-6 overflow-y-auto space-y-6">
          <div>
            <h2 className="text-sm uppercase tracking-wider text-emerald-400 font-bold mb-2">Lab Instructions</h2>
            <pre className="whitespace-pre-wrap font-sans text-sm text-slate-300 leading-relaxed">
              {template.instructions_md}
            </pre>
          </div>

          {session.grading_details?.checks && (
            <div className="border-t border-slate-800 pt-4">
              <h3 className="text-sm font-bold mb-3 flex items-center gap-2">
                <Award className="w-4 h-4 text-emerald-400" /> Auto-Grading Verification
              </h3>
              <div className="space-y-2">
                {session.grading_details.checks.map((c: any) => (
                  <div key={c.check_id} className={`p-3 rounded-lg border text-xs flex justify-between ${
                    c.passed ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300" : "bg-red-500/10 border-red-500/30 text-red-300"
                  }`}>
                    <span>{c.description}</span>
                    <span className="font-bold">{c.passed ? `+${c.points_awarded} pts` : "Failed"}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-8 p-4 h-full">
          <TerminalEmulator sessionId={sessionId} />
        </div>
      </div>
    </div>
  );
}