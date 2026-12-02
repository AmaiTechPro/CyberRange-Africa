"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Users, FileDown, Send, PlusCircle } from "lucide-react";

export default function InstructorCommandCenterPage() {
  const [cohort, setCohort] = useState<any>(null);
  const [studentId, setStudentId] = useState("");
  const [labSlug, setLabSlug] = useState("");
  const [dueNote, setDueNote] = useState("CCNA Weekly Practical Assignment");
  const [msg, setMsg] = useState("");

  const [modNum, setModNum] = useState(1);
  const [question, setQuestion] = useState("");
  const [opt0, setOpt0] = useState("");
  const [opt1, setOpt1] = useState("");
  const [opt2, setOpt2] = useState("");
  const [opt3, setOpt3] = useState("");
  const [ansIdx, setAnsIdx] = useState(0);

  useEffect(() => {
    api.get("/academy/instructor/cohort").then((res) => {
      setCohort(res.data);
      if (res.data.students?.[0]) setStudentId(res.data.students[0].id);
      if (res.data.labs?.[0]) setLabSlug(res.data.labs[0].slug);
    }).catch(() => {});
  }, []);

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!studentId || !labSlug) return;
    await api.post("/academy/instructor/assign", { student_id: studentId, lab_slug: labSlug, due_note: dueNote });
    setMsg("Lab assigned to student successfully.");
  };

  const handleAddQuestion = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/academy/instructor/custom-exam", {
      module_number: modNum,
      question,
      options: [opt0, opt1, opt2, opt3],
      answer_index: ansIdx,
    });
    setQuestion("");
    setOpt0("");
    setOpt1("");
    setOpt2("");
    setOpt3("");
    setMsg(`Custom exam question added to Module ${modNum}.`);
  };

  const exportCsv = () => {
    if (!cohort?.students) return;
    const header = "Full Name,Email,XP,Level,Readiness %,Modules Passed,Labs Completed,Troubleshooting\n";
    const body = cohort.students
      .map((s: any) => `"${s.full_name}","${s.email}",${s.xp_points},${s.level},${s.readiness_pct},${s.modules_passed},${s.guided_labs_completed},${s.troubleshooting_completed}`)
      .join("\n");
    const blob = new Blob([header + body], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "CyberRange-Academy-Cohort-Readiness.csv";
    a.click();
  };

  if (!cohort) {
    return <main className="max-w-6xl mx-auto px-4 py-12 text-slate-400 text-sm">Instructor / Admin access required.</main>;
  }

  return (
    <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Users className="w-6 h-6 text-emerald-400" /> Instructor &amp; Cohort Command Center
          </h1>
          <p className="text-xs text-slate-400 mt-1">Monitor CCNA 200-301 readiness, assign labs, build custom exams, and export cohort reports.</p>
        </div>
        <button
          onClick={exportCsv}
          className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs inline-flex items-center gap-1.5"
        >
          <FileDown className="w-4 h-4" /> Export Cohort CSV Report
        </button>
      </div>

      {msg && <div className="px-4 py-2.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs">{msg}</div>}

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
            <tr>
              <th className="py-3 px-4">Student</th>
              <th className="py-3 px-3">XP / Level</th>
              <th className="py-3 px-3">CCNA Readiness</th>
              <th className="py-3 px-3">Modules</th>
              <th className="py-3 px-3">Labs</th>
              <th className="py-3 px-3">Break-Fix</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {(cohort.students || []).map((s: any) => (
              <tr key={s.id} className="text-slate-200">
                <td className="py-3 px-4 font-semibold">
                  {s.full_name} <div className="text-[11px] text-slate-400 font-normal">{s.email}</div>
                </td>
                <td className="py-3 px-3 font-mono text-amber-400">{s.xp_points} XP (Lvl {s.level})</td>
                <td className="py-3 px-3 font-bold text-emerald-400">{s.readiness_pct}%</td>
                <td className="py-3 px-3">{s.modules_passed}/{s.total_modules}</td>
                <td className="py-3 px-3">{s.guided_labs_completed}/{s.total_guided_labs}</td>
                <td className="py-3 px-3">{s.troubleshooting_completed}/{s.total_troubleshooting}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <form onSubmit={handleAssign} className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h2 className="text-sm font-bold text-white flex items-center gap-1.5">
            <Send className="w-4 h-4 text-sky-400" /> Assign Lab to Student
          </h2>
          <select value={studentId} onChange={(e) => setStudentId(e.target.value)} className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white">
            {(cohort.students || []).map((s: any) => (
              <option key={s.id} value={s.id}>{s.full_name} ({s.email})</option>
            ))}
          </select>
          <select value={labSlug} onChange={(e) => setLabSlug(e.target.value)} className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white">
            {(cohort.labs || []).map((l: any) => (
              <option key={l.slug} value={l.slug}>{l.title}</option>
            ))}
          </select>
          <input value={dueNote} onChange={(e) => setDueNote(e.target.value)} className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white" />
          <button type="submit" className="w-full py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs">
            Assign Lab
          </button>
        </form>

        <form onSubmit={handleAddQuestion} className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h2 className="text-sm font-bold text-white flex items-center gap-1.5">
            <PlusCircle className="w-4 h-4 text-emerald-400" /> Add Custom Module Exam Question
          </h2>
          <select value={modNum} onChange={(e) => setModNum(Number(e.target.value))} className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white">
            {(cohort.modules || []).map((m: any) => (
              <option key={m.module_number} value={m.module_number}>Module {m.module_number}: {m.title}</option>
            ))}
          </select>
          <input required placeholder="Exam question prompt..." value={question} onChange={(e) => setQuestion(e.target.value)} className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white" />
          <div className="grid grid-cols-2 gap-2">
            <input required placeholder="Option A" value={opt0} onChange={(e) => setOpt0(e.target.value)} className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-white" />
            <input required placeholder="Option B" value={opt1} onChange={(e) => setOpt1(e.target.value)} className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-white" />
            <input required placeholder="Option C" value={opt2} onChange={(e) => setOpt2(e.target.value)} className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-white" />
            <input required placeholder="Option D" value={opt3} onChange={(e) => setOpt3(e.target.value)} className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-white" />
          </div>
          <select value={ansIdx} onChange={(e) => setAnsIdx(Number(e.target.value))} className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-white">
            <option value={0}>Correct Answer: Option A</option>
            <option value={1}>Correct Answer: Option B</option>
            <option value={2}>Correct Answer: Option C</option>
            <option value={3}>Correct Answer: Option D</option>
          </select>
          <button type="submit" className="w-full py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs">
            Publish Question to Module Exam
          </button>
        </form>
      </div>
    </main>
  );
}
