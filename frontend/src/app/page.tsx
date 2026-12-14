"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import HeroArchitectureStage from "@/components/HeroArchitectureStage";
import PublicHeader from "@/components/PublicHeader";
import {
  Shield,
  Terminal,
  Server,
  Cpu,
  Award,
  Network,
  Cloud,
  Workflow,
  BrainCircuit,
  CheckCircle2,
  Search,
  ArrowRight,
  BookOpen,
  Sparkles,
  Globe,
  ExternalLink,
  KeyRound,
  Layers,
  AlertCircle,
} from "lucide-react";

interface CourseItem {
  id: string;
  slug: string;
  track_slug: string;
  title: string;
  code: string;
  description: string;
  route_path: string;
  module_count?: number;
  lab_count?: number;
}

interface AcademicTrackItem {
  id: string;
  slug: string;
  title: string;
  code: string;
  description: string;
  courses: CourseItem[];
}

interface VerifyResult {
  valid?: boolean;
  status?: string;
  name_match?: boolean | null;
  registry_sha256?: string;
  entailment?: {
    summary: string;
    skills: string[];
  };
  certificate?: {
    certificate_number: string;
    credential_type: string;
    recipient_name: string;
    credential_title: string;
    category: string;
    score: number;
    max_points: number;
    instructor_name: string;
    instructor_role: string;
    issuer_name: string;
    issuer_role: string;
    academy_name: string;
    issued_at?: string | null;
  };
}

function getTrackIcon(slug: string, title: string) {
  const key = `${slug} ${title}`.toLowerCase();
  if (key.includes("cyber") || key.includes("sec") || key.includes("soc")) return Shield;
  if (key.includes("auto") || key.includes("netdev") || key.includes("ansible")) return Workflow;
  if (key.includes("cloud") || key.includes("devops") || key.includes("kube")) return Cloud;
  if (key.includes("ai") || key.includes("ml") || key.includes("data")) return BrainCircuit;
  if (key.includes("linux") || key.includes("sys")) return Terminal;
  return Network;
}

export default function HomePage() {
  const [tracks, setTracks] = useState<AcademicTrackItem[]>([]);
  const [selectedTrackSlug, setSelectedTrackSlug] = useState<string>("all");
  const [loadingCatalog, setLoadingCatalog] = useState<boolean>(true);

  const [certInput, setCertInput] = useState("");
  const [verifying, setVerifying] = useState(false);
  const [verifyResult, setVerifyResult] = useState<VerifyResult | null>(null);
  const [verifyError, setVerifyError] = useState<string | null>(null);
  const [isLoggedIn, setIsLoggedIn] = useState(false);

  useEffect(() => {
    const token =
      typeof window !== "undefined" ? localStorage.getItem("token") : null;
    if (token) setIsLoggedIn(true);

    fetch("/api/v1/academy/tracks")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && Array.isArray(data.tracks)) {
          setTracks(data.tracks);
        }
      })
      .catch(() => {})
      .finally(() => setLoadingCatalog(false));
  }, []);

  const handleVerifyCertificate = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = certInput.trim();
    if (!trimmed) return;

    setVerifying(true);
    setVerifyResult(null);
    setVerifyError(null);

    try {
      const res = await fetch(
        `/api/v1/certificates/verify/${encodeURIComponent(trimmed)}`
      );
      const data = await res.json();
      if (!res.ok) {
        setVerifyError(
          data?.detail || "No matching credential found in the public registry."
        );
      } else {
        setVerifyResult(data);
      }
    } catch {
      setVerifyError("Unable to reach verification registry right now.");
    } finally {
      setVerifying(false);
    }
  };

  const visibleTracks =
    selectedTrackSlug === "all"
      ? tracks
      : tracks.filter((t) => t.slug === selectedTrackSlug);

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      {/* Top Navigation */}
      <PublicHeader />

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden border-b border-slate-800/80">
          <HeroArchitectureStage />
          <div className="max-w-7xl mx-auto px-6 py-20 md:py-28 relative">
            <div className="max-w-3xl">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-slate-950/70 backdrop-blur-md border border-emerald-500/40 text-emerald-300 text-xs font-semibold mb-6">
                <Sparkles className="w-3.5 h-3.5" />
                STRUCTURED THEORY • GUIDED ASSESSMENTS • CLOUD SANDBOX LABS
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.1] mb-6 drop-shadow-[0_4px_24px_rgba(2,6,23,0.95)]">
                Build Real Infrastructure Skills.{" "}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-300 via-teal-200 to-cyan-300">
                  Prove Your Mastery.
                </span>
              </h1>

              <p className="text-slate-100 text-lg leading-relaxed max-w-2xl mb-8 drop-shadow-[0_2px_16px_rgba(2,6,23,0.95)]">
                Master foundational theory and real-world engineering across{" "}
                <strong className="text-white">
                  Enterprise Networking, Cybersecurity, Cloud Native, Infrastructure Automation, and AI/ML Systems
                </strong>
                . Progress through structured curriculum modules, knowledge assessments, and instant browser-based cloud labs—with zero local setup required.
              </p>

              <div className="flex flex-wrap items-center gap-4 mb-10">
                <Link
                  href="/register"
                  className="inline-flex items-center gap-2 bg-slate-900/65 hover:bg-slate-800/80 backdrop-blur-md border border-emerald-500/30 text-emerald-300/90 hover:text-emerald-200 font-medium text-sm px-5 py-2.5 rounded-lg transition"
                >
                  Create Free Learner Account
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <a
                  href="#catalog"
                  className="inline-flex items-center gap-2 bg-slate-950/50 hover:bg-slate-900/70 backdrop-blur-md border border-slate-700/60 text-slate-300 hover:text-white text-sm px-5 py-2.5 rounded-lg font-medium transition"
                >
                  Explore Course Catalog
                </a>
              </div>

              <div className="flex flex-wrap items-center gap-6 text-xs text-slate-200 drop-shadow-[0_2px_10px_rgba(2,6,23,0.95)]">
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Structured theory &amp; hands-on labs
                </span>
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Automated state grading &amp; XP
                </span>
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Cryptographically verifiable PDF certificates
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Platform Capabilities Strip */}
        <section className="border-b border-slate-800/80 bg-slate-900/40">
          <div className="max-w-7xl mx-auto px-6 py-10 grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                icon: Terminal,
                title: "Browser PTY Consoles",
                desc: "Low-latency xterm.js WebSocket terminals accessible from any laptop or Chromebook.",
              },
              {
                icon: Cpu,
                title: "Ephemeral Isolation",
                desc: "Dedicated per-learner container namespaces automatically provisioned and cleaned up.",
              },
              {
                icon: Server,
                title: "Multi-Stack Architecture",
                desc: "One unified range spanning Networking, Security, Cloud Native, DevOps, and AI workloads.",
              },
              {
                icon: Award,
                title: "Verified Credentials",
                desc: "Completion certificates backed by a public verification ID and tamper-evident PDF registry.",
              },
            ].map((item, idx) => (
              <div key={idx} className="flex items-start gap-3.5">
                <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 shrink-0">
                  <item.icon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-semibold text-sm text-white mb-1">
                    {item.title}
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    {item.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Dynamic Academic Tracks / Categories from Backend */}
        <section id="domains" className="max-w-7xl mx-auto px-6 py-20">
          <div className="max-w-3xl mb-12">
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
              Multi-Domain Engineering Range
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight mt-2 mb-4">
              Academic Tracks &amp; Subject Areas
            </h2>
            <p className="text-slate-400 text-base">
              Explore structured engineering domains across networking, cybersecurity, cloud infrastructure, automation, and intelligent systems—synced directly with our live curriculum registry.
            </p>
          </div>

          {loadingCatalog ? (
            <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
              {[1, 2, 3, 4].map((n) => (
                <div
                  key={n}
                  className="h-48 rounded-2xl bg-slate-900/60 border border-slate-800 animate-pulse"
                />
              ))}
            </div>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
              {tracks.map((track) => {
                const IconComp = getTrackIcon(track.slug, track.title);
                return (
                  <a
                    key={track.id}
                    href="#catalog"
                    onClick={() => setSelectedTrackSlug(track.slug)}
                    className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 hover:border-emerald-500/40 transition flex flex-col justify-between group"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2 mb-4">
                        <div className="p-2.5 rounded-xl bg-slate-800/80 text-emerald-400 group-hover:bg-emerald-500/10 transition">
                          <IconComp className="w-6 h-6" />
                        </div>
                        <span className="text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full border text-emerald-400 bg-emerald-500/10 border-emerald-500/30">
                          {track.code}
                        </span>
                      </div>
                      <h3 className="text-lg font-bold text-white mb-2">
                        {track.title}
                      </h3>
                      <p className="text-sm text-slate-400 leading-relaxed">
                        {track.description}
                      </p>
                    </div>

                    <div className="mt-5 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
                      <span className="font-medium text-slate-300">
                        {track.courses.length > 0
                          ? `${track.courses.length} ${track.courses.length === 1 ? "Course" : "Courses"}`
                          : "Interactive Lab Track"}
                      </span>
                      <span className="text-emerald-400 font-semibold group-hover:translate-x-0.5 transition">
                        {track.courses.length > 0 ? "Browse →" : "Explore Track →"}
                      </span>
                    </div>
                  </a>
                );
              })}
            </div>
          )}
        </section>

        {/* Dynamic Categorized Course Catalog */}
        <section
          id="catalog"
          className="border-y border-slate-800/80 bg-slate-900/30 py-20"
        >
          <div className="max-w-7xl mx-auto px-6">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-8">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">
                  Live Curriculum Registry
                </span>
                <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight mt-2">
                  Course Catalog by Track
                </h2>
              </div>
              <Link
                href="/register"
                className="inline-flex items-center gap-2 text-sm font-semibold text-emerald-400 hover:text-emerald-300"
              >
                Create free account to enroll
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>

            {/* Category Filter Pills */}
            {tracks.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 mb-10">
                <button
                  onClick={() => setSelectedTrackSlug("all")}
                  className={`px-4 py-2 rounded-xl text-xs font-semibold border transition ${
                    selectedTrackSlug === "all"
                      ? "bg-emerald-500 text-slate-950 border-emerald-400"
                      : "bg-slate-900 text-slate-300 border-slate-800 hover:border-slate-700"
                  }`}
                >
                  All Tracks ({tracks.reduce((sum, t) => sum + t.courses.length, 0)})
                </button>
                {tracks.map((t) => (
                  <button
                    key={t.slug}
                    onClick={() => setSelectedTrackSlug(t.slug)}
                    className={`px-4 py-2 rounded-xl text-xs font-semibold border transition ${
                      selectedTrackSlug === t.slug
                        ? "bg-emerald-500 text-slate-950 border-emerald-400"
                        : "bg-slate-900 text-slate-300 border-slate-800 hover:border-slate-700"
                    }`}
                  >
                    {t.courses.length > 0 ? `${t.title} (${t.courses.length})` : t.title}
                  </button>
                ))}
              </div>
            )}

            {/* Categorized Sections */}
            <div className="space-y-12">
              {visibleTracks.map((track) => (
                <div key={track.id} className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
                    <div>
                      <div className="flex items-center gap-2.5">
                        <h3 className="text-xl font-bold text-white">
                          {track.title}
                        </h3>
                        <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-cyan-300 border border-slate-700">
                          {track.code}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">
                        {track.description}
                      </p>
                    </div>


                  </div>

                  {track.courses.length === 0 ? (
                    <div className="rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900/95 to-emerald-950/20 border border-slate-800 hover:border-emerald-500/40 p-6 sm:p-7 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 transition">
                      <div className="space-y-2 max-w-2xl">
                        <div className="inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-emerald-400">
                          <Terminal className="w-3.5 h-3.5" />
                          <span>Academic Curriculum &amp; Practice Track • {track.code}</span>
                        </div>
                        <h4 className="text-lg font-bold text-white">
                          {track.title} Courses, Theory &amp; Guided Practice
                        </h4>
                        <p className="text-sm text-slate-400 leading-relaxed">
                          Spin up isolated browser terminals and real-world infrastructure topologies in {track.title} with instant automated verification and XP progression.
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-3 shrink-0">
                        <Link
                          href="/register"
                          className="inline-flex items-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold px-5 py-2.5 rounded-xl text-sm transition"
                        >
                          Start Practicing Free
                          <ArrowRight className="w-4 h-4" />
                        </Link>
                        <Link
                          href="/pricing"
                          className="bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium px-4 py-2.5 rounded-xl text-sm transition"
                        >
                          View Access Plans
                        </Link>
                      </div>
                    </div>
                  ) : (
                    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                      {track.courses.map((course) => (
                        <div
                          key={course.id}
                          className="rounded-2xl bg-slate-900 border border-slate-800 p-6 flex flex-col justify-between hover:border-cyan-500/40 transition"
                        >
                          <div>
                            <div className="flex items-center justify-between gap-2 text-xs mb-4">
                              <span className="px-2.5 py-1 rounded-md bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 font-mono font-semibold">
                                {course.code}
                              </span>
                              <span className="text-slate-400 font-medium">
                                {track.title}
                              </span>
                            </div>

                            <h4 className="text-lg font-bold text-white mb-2.5">
                              {course.title}
                            </h4>
                            <p className="text-sm text-slate-400 leading-relaxed mb-6">
                              {course.description}
                            </p>
                          </div>

                          <div>
                            {((course.module_count ?? 0) > 0 ||
                              (course.lab_count ?? 0) > 0) && (
                              <div className="flex items-center gap-4 text-xs text-slate-400 border-t border-slate-800 pt-4 mb-4">
                                {(course.module_count ?? 0) > 0 && (
                                  <span className="flex items-center gap-1.5">
                                    <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
                                    {course.module_count}{" "}
                                    {course.module_count === 1 ? "Module" : "Modules"}
                                  </span>
                                )}
                                {(course.lab_count ?? 0) > 0 && (
                                  <span className="flex items-center gap-1.5">
                                    <Layers className="w-3.5 h-3.5 text-cyan-400" />
                                    {course.lab_count}{" "}
                                    {course.lab_count === 0 ? "Theory &amp; Assessment Track" : course.lab_count === 1 ? "1 Practical Lab + Modules" : `${course.lab_count} Practical Labs + Modules`}
                                  </span>
                                )}
                              </div>
                            )}

                            <div className="flex items-center gap-2.5">
                              <Link
                                href="/register"
                                className="flex-1 text-center bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold py-2.5 px-4 rounded-xl text-sm transition"
                              >
                                Enroll Now
                              </Link>
                              <Link
                                href="/pricing"
                                className="text-center bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium py-2.5 px-3.5 rounded-xl text-sm transition"
                              >
                                Plans &amp; Access
                              </Link>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Public Credential Verification Section */}
        <section id="verify" className="max-w-7xl mx-auto px-6 py-20">
          <div className="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-900 to-slate-950 border border-slate-800 p-8 md:p-12 grid lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-5">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-400 mb-3">
                <Award className="w-4 h-4" />
                Public Credential Registry
              </span>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-white mb-3">
                Verify a CyberRange Certificate
              </h2>
              <p className="text-sm sm:text-base text-slate-400 leading-relaxed">
                Employers, academic institutions, and training partners can validate any CyberRange completion certificate in real time using its unique Certificate ID.
              </p>
            </div>

            <div className="lg:col-span-7">
              <form
                onSubmit={handleVerifyCertificate}
                className="flex flex-col sm:flex-row gap-3"
              >
                <div className="relative flex-1">
                  <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={certInput}
                    onChange={(e) => setCertInput(e.target.value)}
                    placeholder="Enter Certificate ID (e.g., CRA-2026-XXXXXXXX)"
                    className="w-full bg-slate-950 border border-slate-700 focus:border-emerald-500 rounded-xl pl-10 pr-4 py-3 text-sm text-white placeholder-slate-500 outline-none"
                  />
                </div>
                <button
                  type="submit"
                  disabled={verifying}
                  className="bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold px-6 py-3 rounded-xl text-sm transition shrink-0"
                >
                  {verifying ? "Checking..." : "Verify ID"}
                </button>
              </form>

              {verifyError && (
                <div className="mt-4 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{verifyError}</span>
                </div>
              )}

              {verifyResult && verifyResult.certificate && (
                <div className="mt-4 p-5 rounded-2xl bg-slate-950 border border-emerald-500/40 text-xs space-y-3 shadow-xl">
                  <div className="flex items-center justify-between gap-2 border-b border-slate-800 pb-2.5">
                    <div className="flex items-center gap-2 text-emerald-400 font-bold">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>
                        Verified Authentic Credential ({verifyResult.status || "ACTIVE"})
                      </span>
                    </div>
                    <Link
                      href={`/verify/${encodeURIComponent(verifyResult.certificate.certificate_number)}`}
                      className="text-cyan-400 hover:text-cyan-300 font-semibold underline"
                    >
                      Open Full Dossier →
                    </Link>
                  </div>

                  <div className="grid sm:grid-cols-2 gap-2.5 text-slate-200">
                    <div>
                      <span className="text-slate-400 block text-[11px]">
                        Awarded To
                      </span>
                      <strong className="text-sm text-white">
                        {verifyResult.certificate.recipient_name}
                      </strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[11px]">
                        Credential Earned
                      </span>
                      <strong className="text-white">
                        {verifyResult.certificate.credential_title}
                      </strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[11px]">
                        Issued &amp; Signed By
                      </span>
                      <span>
                        {verifyResult.certificate.issuer_name} •{" "}
                        {verifyResult.certificate.academy_name}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[11px]">
                        Date &amp; Assessment Score
                      </span>
                      <span>
                        {verifyResult.certificate.issued_at
                          ? new Date(
                              verifyResult.certificate.issued_at
                            ).toLocaleDateString("en-US", {
                              year: "numeric",
                              month: "short",
                              day: "numeric",
                            })
                          : "Verified"}{" "}
                        •{" "}
                        <strong className="text-emerald-400">
                          {verifyResult.certificate.score}/
                          {verifyResult.certificate.max_points} pts
                        </strong>
                      </span>
                    </div>
                  </div>

                  {verifyResult.entailment && (
                    <div className="pt-2 border-t border-slate-800/80 space-y-1.5">
                      <span className="text-slate-400 block text-[11px]">
                        What Was Entailed
                      </span>
                      <p className="text-slate-300 leading-relaxed">
                        {verifyResult.entailment.summary}
                      </p>
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {verifyResult.entailment.skills.map((skill, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-0.5 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-[11px]"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Independent Training Academies & Institutional Ecosystem */}
        <section
          id="partner"
          className="border-t border-slate-800/80 bg-slate-900/40 py-16"
        >
          <div className="max-w-7xl mx-auto px-6 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-8">
            <div className="max-w-2xl">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-400 mb-2">
                <Globe className="w-4 h-4" />
                Authorized Training Academies &amp; Facilitators
              </div>
              <h3 className="text-2xl font-bold text-white mb-2">
                Learn Self-Paced or Through an Independent Academy Partner
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                CyberRange operates as an independent lab and credentialing platform—enroll directly anytime, or join an instructor-led cohort facilitated by an authorized third-party academy such as{" "}
                <strong className="text-slate-200">Nexus Pro Solutions</strong>{" "}
                using an academy-issued enrollment pass.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <Link
                href="/pricing"
                className="inline-flex items-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold px-5 py-3 rounded-xl text-sm transition"
              >
                Direct Learner Plans
              </Link>
              <Link
                href="/enrol/claim"
                className="inline-flex items-center gap-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-white font-semibold px-5 py-3 rounded-xl text-sm transition"
              >
                Redeem Academy Pass
              </Link>
              <a
                href="https://nexus-ke.vercel.app"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-300 px-3 py-3 transition"
              >
                Nexus Pro Academy
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </section>
      </main>

      {/* Structured Footer */}
      <footer className="border-t border-slate-800 bg-slate-950 text-slate-400 text-xs">
        <div className="max-w-7xl mx-auto px-6 py-12 grid sm:grid-cols-2 lg:grid-cols-4 gap-8">
          <div>
            <div className="flex items-center gap-2 text-white font-bold text-sm mb-3">
              <Shield className="w-4 h-4 text-emerald-400" />
              <span>CyberRange Learning Center</span>
            </div>
            <p className="leading-relaxed text-slate-400">
              Cloud-native practical lab infrastructure for Networking, Cybersecurity, Automation, Systems Engineering, and AI/ML learners.
            </p>
          </div>

          <div>
            <h4 className="text-white font-semibold mb-3">Academic Tracks</h4>
            <ul className="space-y-2">
              {tracks.map((t) => (
                <li key={t.id}>
                  <a
                    href="#catalog"
                    onClick={() => setSelectedTrackSlug(t.slug)}
                    className="hover:text-emerald-400 transition"
                  >
                    {t.title}
                  </a>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h4 className="text-white font-semibold mb-3">Learner Access</h4>
            <ul className="space-y-2">
              <li>
                <Link href="/register" className="hover:text-emerald-400 transition">
                  Create Free Account
                </Link>
              </li>
              <li>
                <Link href="/login" className="hover:text-emerald-400 transition">
                  Student &amp; Instructor Login
                </Link>
              </li>
              <li>
                <Link href="/enrol/claim" className="hover:text-emerald-400 transition">
                  Redeem Access Pass
                </Link>
              </li>
              <li>
                <a href="#verify" className="hover:text-emerald-400 transition">
                  Verify a Certificate
                </a>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-white font-semibold mb-3">Ecosystem</h4>
            <ul className="space-y-2">
              <li>
                <a
                  href="https://nexus-ke.vercel.app"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="hover:text-emerald-400 transition"
                >
                  Nexus Pro Solutions Portal
                </a>
              </li>
              <li>
                <Link
                  href="/forgot-password"
                  className="hover:text-emerald-400 transition"
                >
                  Account Recovery
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="border-t border-slate-900">
          <div className="max-w-7xl mx-auto px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-4 text-slate-500">
            <p>© 2026 CyberRange Learning Center. All rights reserved.</p>
            <p>Structured Technical Curriculum • Cloud Lab Infrastructure • Verified Credential Registry</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
