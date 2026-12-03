"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Trophy } from "lucide-react";

export default function AcademyLeaderboardPage() {
  const [board, setBoard] = useState<any[]>([]);

  useEffect(() => {
    api.get("/academy/leaderboard").then((res) => setBoard(res.data.leaderboard || [])).catch(() => {});
  }, []);

  return (
    <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center gap-3">
        <Trophy className="w-7 h-7 text-amber-400" />
        <div>
          <h1 className="text-2xl font-bold text-white">CyberRange Learning Center Global Leaderboard</h1>
          <p className="text-xs text-slate-400">Ranked by practical lab XP, module mastery, and verified credentials.</p>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950 text-slate-400 uppercase border-b border-slate-800">
            <tr>
              <th className="py-3 px-4">Rank</th>
              <th className="py-3 px-4">Engineer</th>
              <th className="py-3 px-4">Level</th>
              <th className="py-3 px-4">Streak</th>
              <th className="py-3 px-4">Certificates</th>
              <th className="py-3 px-4 text-right">Total XP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {board.map((r) => (
              <tr key={r.user_id} className={r.is_me ? "bg-emerald-500/10 text-white" : "text-slate-200"}>
                <td className="py-3 px-4 font-mono font-bold text-amber-400">#{r.rank}</td>
                <td className="py-3 px-4 font-semibold">
                  {r.full_name} <span className="text-slate-500 font-normal">({r.country})</span>
                </td>
                <td className="py-3 px-4">Lvl {r.level}</td>
                <td className="py-3 px-4 text-orange-400 font-semibold">{r.streak}d</td>
                <td className="py-3 px-4 text-emerald-400 font-semibold">{r.certificates}</td>
                <td className="py-3 px-4 text-right font-mono font-bold text-emerald-300">{r.xp_points} XP</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </main>
  );
}
