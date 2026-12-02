// frontend/src/app/dashboard/instructor/page.tsx
"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface RubricCheck {
  id: string;
  description: string;
  cmd: string;
  expected: string;
  points: number;
}

interface TargetNode {
  hostname: string;
  image: string;
}

export default function InstructorDashboard() {
  const [analytics, setAnalytics] = useState<any>(null);
  const [templates, setTemplates] = useState<any[]>([]);
  const [statusMsg, setStatusMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [publishing, setPublishing] = useState(false);

  const [labForm, setLabForm] = useState({
    slug: "",
    title: "",
    description: "",
    category: "linux",
    difficulty: "Intermediate",
    docker_image: "ubuntu:22.04",
    ttl_minutes: 60,
    network_isolated: true,
    instructions_md: "### Objectives\n1. Create `/opt/audit.sh` with permissions `750`.\n2. Write `READY` to `/opt/status.txt`.",
  });

  const [checks, setChecks] = useState<RubricCheck[]>([
    {
      id: "c1",
      description: "Verify script permissions (750)",
      cmd: "stat -c '%a' /opt/audit.sh 2>/dev/null || echo missing",
      expected: "750",
      points: 50,
    },
    {
      id: "c2",
      description: "Verify status flag output",
      cmd: "cat /opt/status.txt 2>/dev/null || echo missing",
      expected: "READY",
      points: 50,
    },
  ]);

  const [targets, setTargets] = useState<TargetNode[]>([]);

  const loadAll = () => {
    api.get("/analytics/instructor").then((res) => setAnalytics(res.data)).catch(() => {});
    api.get("/labs/templates").then((res) => setTemplates(res.data)).catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const totalPoints = checks.reduce((acc, c) => acc + (Number(c.points) || 0), 0);

  const addCheck = () => {
    const nextIdx = checks.length + 1;
    setChecks([
      ...checks,
      { id: `c${nextIdx}`, description: `Check #${nextIdx}`, cmd: "", expected: "", points: 25 },
    ]);
  };

  const updateCheck = (idx: number, field: keyof RubricCheck, value: string | number) => {
    const copy = [...checks];
    copy[idx] = { ...copy[idx], [field]: value };
    setChecks(copy);
  };

  const removeCheck = (idx: number) => {
    if (checks.length <= 1) return;
    setChecks(checks.filter((_, i) => i !== idx));
  };

  const addTarget = () => {
    setTargets([...targets, { hostname: `target-${targets.length + 1}`, image: "bkimminich/juice-shop:latest" }]);
  };

  const createLab = async (e: React.FormEvent) => {
    e.preventDefault();
    setPublishing(true);
    setStatusMsg(null);
    try {
      await api.post("/labs/templates", {
        slug: labForm.slug.trim().toLowerCase(),
        title: labForm.title.trim(),
        description: labForm.description.trim(),
        category: labForm.category,
        difficulty: labForm.difficulty,
        docker_image: labForm.docker_image.trim(),
        ttl_minutes: Number(labForm.ttl_minutes) || 60,
        max_points: totalPoints || 100,
        network_isolated: labForm.network_isolated,
        topology_spec: targets.length > 0 ? { targets } : {},
        instructions_md: labForm.instructions_md,
        grading_rubric: checks.map((c, idx) => ({
          id: c.id || `c${idx + 1}`,
          type: "exec",
          description: c.description,
          cmd: c.cmd,
          expected: c.expected,
          points: Number(c.points) || 0,
        })),
      });
      setStatusMsg({ type: "ok", text: `Published "${labForm.title}" (${totalPoints} pts) to Student Catalog!` });
      setLabForm({ ...labForm, slug: "", title: "", description: "" });
      loadAll();
    } catch (err: any) {
      setStatusMsg({
        type: "err",
        text: err?.response?.data?.detail || "Failed to publish lab template (check unique slug).",
      });
    } finally {
      setPublishing(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-10 space-y-10">
      <div>
        <h1 className="text-3xl font-bold">Instructor Studio &amp; Cohort Analytics</h1>
        <p className="text-sm text-slate-400 mt-1">
          Author single-node or multi-target container labs with automated shell verification rubrics.
        </p>
      </div>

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

      <div className="grid lg:grid-cols-12 gap-8">
        {/* Lab Builder Form */}
        <form onSubmit={createLab} className="lg:col-span-7 bg-slate-900 border border-slate-800 p-6 rounded-2xl space-y-5">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-bold">Publish Custom Lab</h2>
            <span className="text-xs font-semibold px-2.5 py-1 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
              Total Rubric: {totalPoints} pts
            </span>
          </div>

          {statusMsg && (
            <div
              className={`px-4 py-2.5 rounded-xl border text-sm ${
                statusMsg.type === "ok"
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                  : "bg-rose-500/10 border-rose-500/30 text-rose-300"
              }`}
            >
              {statusMsg.text}
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Unique Slug</label>
              <input
                placeholder="e.g., ssh-hardening-lab"
                required
                value={labForm.slug}
                onChange={(e) => setLabForm({ ...labForm, slug: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Lab Title</label>
              <input
                placeholder="e.g., Linux SSH & Sudo Hardening"
                required
                value={labForm.title}
                onChange={(e) => setLabForm({ ...labForm, title: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Description</label>
            <input
              placeholder="Short summary shown on the Student Catalog card"
              required
              value={labForm.description}
              onChange={(e) => setLabForm({ ...labForm, description: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
            />
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Domain Track</label>
              <select
                value={labForm.category}
                onChange={(e) => setLabForm({ ...labForm, category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              >
                <option value="networking">Networking</option>
                <option value="cybersecurity">Cybersecurity</option>
                <option value="linux">Linux</option>
                <option value="cloud">Cloud</option>
                <option value="soc">SOC</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Difficulty</label>
              <select
                value={labForm.difficulty}
                onChange={(e) => setLabForm({ ...labForm, difficulty: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Session TTL (mins)</label>
              <input
                type="number"
                min={15}
                max={240}
                value={labForm.ttl_minutes}
                onChange={(e) => setLabForm({ ...labForm, ttl_minutes: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4 items-end">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Primary Workspace Image</label>
              <input
                placeholder="ubuntu:22.04"
                required
                value={labForm.docker_image}
                onChange={(e) => setLabForm({ ...labForm, docker_image: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm font-mono"
              />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300 pb-2.5 cursor-pointer">
              <input
                type="checkbox"
                checked={labForm.network_isolated}
                onChange={(e) => setLabForm({ ...labForm, network_isolated: e.target.checked })}
                className="rounded border-slate-700 bg-slate-950 text-emerald-500"
              />
              <span>Isolate lab bridge network (block outbound internet)</span>
            </label>
          </div>

          {/* Optional Multi-Target Topology Nodes */}
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3">
            <div className="flex justify-between items-center">
              <div>
                <div className="text-xs font-bold text-slate-200">Multi-Target Topology (Optional)</div>
                <div className="text-[11px] text-slate-400">
                  Attach secondary containers (e.g., OWASP Juice Shop, FRR peer) on the same isolated network.
                </div>
              </div>
              <button
                type="button"
                onClick={addTarget}
                className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-emerald-400"
              >
                + Add Target
              </button>
            </div>
            {targets.map((t, idx) => (
              <div key={idx} className="grid grid-cols-12 gap-2 items-center">
                <input
                  placeholder="hostname (e.g., target-web)"
                  value={t.hostname}
                  onChange={(e) => {
                    const copy = [...targets];
                    copy[idx].hostname = e.target.value;
                    setTargets(copy);
                  }}
                  className="col-span-4 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs font-mono"
                />
                <input
                  placeholder="image (e.g., bkimminich/juice-shop)"
                  value={t.image}
                  onChange={(e) => {
                    const copy = [...targets];
                    copy[idx].image = e.target.value;
                    setTargets(copy);
                  }}
                  className="col-span-7 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={() => setTargets(targets.filter((_, i) => i !== idx))}
                  className="col-span-1 text-rose-400 text-xs font-bold"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Student Lab Guide (Markdown)</label>
            <textarea
              rows={4}
              value={labForm.instructions_md}
              onChange={(e) => setLabForm({ ...labForm, instructions_md: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm font-mono"
            />
          </div>

          {/* Multi-Check Automated Grading Rubric */}
          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <label className="text-xs font-bold text-slate-200">Automated Grading Checks</label>
              <button
                type="button"
                onClick={addCheck}
                className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-emerald-400"
              >
                + Add Check
              </button>
            </div>
            {checks.map((chk, idx) => (
              <div key={idx} className="p-3 rounded-xl border border-slate-800 bg-slate-950/70 space-y-2">
                <div className="flex gap-2">
                  <input
                    placeholder="Check Description"
                    value={chk.description}
                    onChange={(e) => updateCheck(idx, "description", e.target.value)}
                    className="flex-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs"
                  />
                  <input
                    type="number"
                    min={5}
                    max={100}
                    value={chk.points}
                    onChange={(e) => updateCheck(idx, "points", Number(e.target.value))}
                    className="w-20 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs text-right"
                  />
                  {checks.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeCheck(idx)}
                      className="px-2 text-rose-400 text-xs font-bold"
                    >
                      ✕
                    </button>
                  )}
                </div>
                <div className="grid sm:grid-cols-3 gap-2">
                  <input
                    placeholder="Bash verification command"
                    value={chk.cmd}
                    onChange={(e) => updateCheck(idx, "cmd", e.target.value)}
                    className="sm:col-span-2 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs font-mono"
                  />
                  <input
                    placeholder="Expected stdout"
                    value={chk.expected}
                    onChange={(e) => updateCheck(idx, "expected", e.target.value)}
                    className="px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs font-mono"
                  />
                </div>
              </div>
            ))}
          </div>

          <button
            type="submit"
            disabled={publishing}
            className="w-full py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold text-sm transition"
          >
            {publishing ? "Publishing..." : "Publish Lab Template"}
          </button>
        </form>

        {/* Right Column: Published Catalog & Recent Submissions */}
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h2 className="text-lg font-bold mb-4">Published Lab Catalog ({templates.length})</h2>
            <div className="space-y-2.5 max-h-72 overflow-y-auto">
              {templates.map((tpl: any) => (
                <div key={tpl.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-center text-sm">
                  <div>
                    <div className="font-semibold text-slate-100">{tpl.title}</div>
                    <div className="text-xs text-slate-400 uppercase">
                      {tpl.category} • {tpl.difficulty} • {tpl.ttl_minutes}m
                    </div>
                  </div>
                  <span className="text-xs font-bold text-emerald-400">{tpl.max_points} pts</span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h2 className="text-lg font-bold mb-4">Recent Student Submissions</h2>
            <div className="space-y-3">
              {analytics?.recent_submissions?.length ? (
                analytics.recent_submissions.map((sub: any) => (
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
                ))
              ) : (
                <div className="text-sm text-slate-400">No student submissions recorded yet.</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
