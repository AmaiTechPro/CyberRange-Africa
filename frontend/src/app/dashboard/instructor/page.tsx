// frontend/src/app/dashboard/instructor/page.tsx
"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function InstructorDashboard() {
  const [analytics, setAnalytics] = useState<any>(null);
  const [labForm, setLabForm] = useState({
    slug: "",
    title: "",
    description: "",
    category: "linux",
    docker_image: "cyberrange/linux-ubuntu:latest",
    instructions_md: "### Objectives\n1. Complete task.",
    check_cmd: "test -f /root/flag.txt && echo OK",
    check_expected: "OK",
  });

  useEffect(() => {
    api.get("/analytics/instructor").then((res) => setAnalytics(res.data));
  }, []);

  const createLab = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/labs/templates", {
      slug: labForm.slug,
      title: labForm.title,
      description: labForm.description,
      category: labForm.category,
      docker_image: labForm.docker_image,
      instructions_md: labForm.instructions_md,
      grading_rubric: [
        { id: "c1", description: "Automated Verification", cmd: labForm.check_cmd, expected: labForm.check_expected, points: 100 }
      ],
    });
    alert("Custom lab published to Student Catalog!");
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-10 space-y-10">
      <h1 className="text-3xl font-bold">Instructor Studio & Cohort Analytics</h1>

      {analytics && (
        <div className="grid md:grid-cols-3 gap-6">
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <div className="text-sm text-slate-400">Enrolled Students</div>
            <div className="text-3xl font-bold mt-1">{analytics.total_students}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <div className="text-sm text-slate-400">Completed Lab Sessions</div>
            <div className="text-3xl font-bold mt-1 text-emerald-400">{analytics.total_completions}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <div className="text-sm text-slate-400">Average Cohort Score</div>
            <div className="text-3xl font-bold mt-1">{analytics.average_score}%</div>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-8">
        <form onSubmit={createLab} className="bg-slate-900 border border-slate-800 p-6 rounded-2xl space-y-4">
          <h2 className="text-xl font-bold">Publish Custom Lab</h2>
          <input placeholder="Slug (e.g., custom-acl-lab)" required value={labForm.slug}
            onChange={(e) => setLabForm({ ...labForm, slug: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm" />
          <input placeholder="Lab Title" required value={labForm.title}
            onChange={(e) => setLabForm({ ...labForm, title: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm" />
          <input placeholder="Description" required value={labForm.description}
            onChange={(e) => setLabForm({ ...labForm, description: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm" />
          <select value={labForm.category} onChange={(e) => setLabForm({ ...labForm, category: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm">
            <option value="networking">Networking</option>
            <option value="cybersecurity">Cybersecurity</option>
            <option value="linux">Linux</option>
            <option value="cloud">Cloud</option>
            <option value="soc">SOC</option>
          </select>
          <input placeholder="Docker Image" required value={labForm.docker_image}
            onChange={(e) => setLabForm({ ...labForm, docker_image: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm" />
          <textarea rows={3} placeholder="Markdown Instructions" value={labForm.instructions_md}
            onChange={(e) => setLabForm({ ...labForm, instructions_md: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm" />
          <input placeholder="Auto-Grading Bash Command" value={labForm.check_cmd}
            onChange={(e) => setLabForm({ ...labForm, check_cmd: e.target.value })}
            className="w-full px-3 py-2 rounded bg-slate-950 border border-slate-800 text-sm" />
          <button type="submit" className="w-full py-2.5 rounded-lg bg-emerald-500 text-slate-950 font-bold text-sm">
            Publish Lab Template
          </button>
        </form>

        <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
          <h2 className="text-xl font-bold mb-4">Recent Student Submissions</h2>
          <div className="space-y-3">
            {analytics?.recent_submissions?.map((sub: any) => (
              <div key={sub.session_id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between text-sm">
                <div>
                  <div className="font-semibold">{sub.student}</div>
                  <div className="text-xs text-slate-400">{sub.lab}</div>
                </div>
                <div className="text-right">
                  <div className="font-bold text-emerald-400">{sub.score} pts</div>
                  <div className="text-xs uppercase text-slate-500">{sub.status}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}