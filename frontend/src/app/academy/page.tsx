// frontend/src/app/academy/page.tsx
"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { ArrowRight, BookOpen, Layers, Shield, Sparkles, Users } from "lucide-react";

interface CourseItem {
  id: string;
  slug: string;
  track_slug: string;
  title: string;
  code: string;
  description: string;
  route_path: string;
}

interface TrackItem {
  id: string;
  slug: string;
  title: string;
  code: string;
  description: string;
  courses: CourseItem[];
  faculty: { id: string; full_name: string; bio: string }[];
}

const DEFAULT_TRACKS: TrackItem[] = [
  {
    id: "networking",
    slug: "networking",
    title: "Networking",
    code: "NET-DEPT",
    description: "Enterprise Routing, Switching, Campus Architecture, WAN, and IP Services.",
    courses: [
      {
        id: "ccna-200-301",
        slug: "ccna-200-301",
        track_slug: "networking",
        title: "Cisco CCNA 200-301 Enterprise Mastery",
        code: "CCNA-301",
        description:
          "Complete 6-Domain, 55-Section Cisco CCNA curriculum with isolated labs, troubleshooting tickets, interactive simulators, and capstone verification.",
        route_path: "/academy/ccna-v2",
      },
    ],
    faculty: [],
  },
];

export default function AcademyCatalogPage() {
  const [tracks, setTracks] = useState<TrackItem[]>(DEFAULT_TRACKS);
  const [selectedTrack, setSelectedTrack] = useState<string>("all");

  useEffect(() => {
    api.get("/academy/tracks")
      .then((res) => {
        if (res.data?.tracks?.length) {
          setTracks(res.data.tracks);
        }
      })
      .catch(() => {});
  }, []);

  const visibleTracks = selectedTrack === "all" ? tracks : tracks.filter((t) => t.slug === selectedTrack);

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <section className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-7 space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold">
          <Sparkles className="w-3.5 h-3.5" /> CyberRange Learning Center · Academic Tracks &amp; Courses
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
          Explore Academic Tracks &amp; Courses
        </h1>
        <p className="text-xs sm:text-sm text-slate-300 max-w-3xl leading-relaxed">
          Select an academic discipline below to view enrolled courses, assigned faculty, hands-on network/security labs,
          and verified certification pathways.
        </p>

        {/* Track Filter Pills */}
        <div className="flex flex-wrap gap-2 pt-2">
          <button
            onClick={() => setSelectedTrack("all")}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-bold border transition ${
              selectedTrack === "all"
                ? "bg-emerald-500 text-slate-950 border-emerald-400"
                : "bg-slate-900/80 text-slate-300 border-slate-700 hover:border-slate-500"
            }`}
          >
            All Tracks ({tracks.length})
          </button>
          {tracks.map((t) => (
            <button
              key={t.slug}
              onClick={() => setSelectedTrack(t.slug)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-bold border transition ${
                selectedTrack === t.slug
                  ? "bg-emerald-500 text-slate-950 border-emerald-400"
                  : "bg-slate-900/80 text-slate-300 border-slate-700 hover:border-slate-500"
              }`}
            >
              {t.title} ({t.courses.length})
            </button>
          ))}
        </div>
      </section>

      {/* Track Sections */}
      <div className="space-y-8">
        {visibleTracks.map((track) => (
          <section
            key={track.slug}
            className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-5"
          >
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-800 pb-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2 text-xs font-mono">
                  <span className="text-emerald-400 font-bold">{track.code}</span>
                  <span className="text-slate-600">·</span>
                  <span className="text-cyan-300">{track.courses.length} Active Course{track.courses.length === 1 ? "" : "s"}</span>
                </div>
                <h2 className="text-2xl font-extrabold text-white">{track.title} Track</h2>
                <p className="text-xs sm:text-sm text-slate-400">{track.description}</p>
              </div>
              <div className="text-xs text-slate-300 bg-slate-950/80 border border-slate-800 rounded-xl px-3.5 py-2 flex items-center gap-2">
                <Users className="w-4 h-4 text-emerald-400" />
                <span>
                  Lead Faculty:{" "}
                  <strong className="text-white">
                    {track.faculty.length > 0
                      ? track.faculty.map((f) => f.full_name).join(", ")
                      : "Brian David Amai"}
                  </strong>
                </span>
              </div>
            </div>

            {track.courses.length === 0 ? (
              <div className="rounded-xl border border-slate-800/80 bg-slate-950/50 p-5 text-xs text-slate-400 flex items-center gap-2.5">
                <Shield className="w-4 h-4 text-cyan-400" />
                Curriculum modules for the <strong className="text-slate-200">{track.title}</strong> track are being finalized by assigned department faculty.
              </div>
            ) : (
              <div className="grid md:grid-cols-2 gap-5">
                {track.courses.map((course) => (
                  <article
                    key={course.slug}
                    className="rounded-2xl border border-cyan-500/35 bg-gradient-to-br from-cyan-950/20 via-slate-900 to-slate-950 p-6 flex flex-col justify-between gap-5"
                  >
                    <div className="space-y-2.5">
                      <div className="flex items-center justify-between text-xs font-mono">
                        <span className="text-cyan-300 font-bold inline-flex items-center gap-1.5">
                          <Layers className="w-3.5 h-3.5" /> {course.code}
                        </span>
                        <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[11px] font-bold">
                          {track.title}
                        </span>
                      </div>
                      <h3 className="text-xl font-extrabold text-white">{course.title}</h3>
                      <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">{course.description}</p>
                    </div>
                    <Link
                      href={course.route_path}
                      className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs transition"
                    >
                      <BookOpen className="w-4 h-4" /> Enter Course <ArrowRight className="w-4 h-4" />
                    </Link>
                  </article>
                ))}
              </div>
            )}
          </section>
        ))}
      </div>
    </main>
  );
}
