"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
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

interface TrackItem {
  id?: number;
  slug?: string;
  title: string;
  subtitle?: string;
  description?: string;
  category?: string;
  level?: string;
  module_count?: number;
  lab_count?: number;
  is_published?: boolean;
}

interface VerifyResult {
  valid?: boolean;
  status?: string;
  name_match?: boolean | null;
  delivery_partner?: string;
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

const SUBJECT_DOMAINS = [
  {
    icon: Network,
    title: "Enterprise Networking",
    tag: "LIVE TRACKS",
    tagColor: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
    desc: "Configure real FRRouting daemons, VLAN trunks, OSPF/BGP peering, NAT, ACLs, and multi-router topologies in browser PTY consoles.",
  },
  {
    icon: Shield,
    title: "Cybersecurity & SOC",
    tag: "LIVE TRACKS",
    tagColor: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
    desc: "Practice packet forensics, firewall hardening, intrusion triage, phishing defense, and defensive blue-team investigations in isolated sandboxes.",
  },
  {
    icon: Workflow,
    title: "Infrastructure Automation",
    tag: "NETDEVOPS",
    tagColor: "text-cyan-400 bg-cyan-500/10 border-cyan-500/30",
    desc: "Automate network provisioning and server configuration using Python, REST APIs, Ansible playbooks, Git workflows, and CI/CD pipelines.",
  },
  {
    icon: Cloud,
    title: "Cloud Native & Containers",
    tag: "CLOUD LABS",
    tagColor: "text-cyan-400 bg-cyan-500/10 border-cyan-500/30",
    desc: "Deploy containerized microservices, inspect Linux namespaces, orchestrate Kubernetes workloads, and master cloud security posture.",
  },
  {
    icon: Terminal,
    title: "Linux & Systems Engineering",
    tag: "CORE FOUNDATIONS",
    tagColor: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
    desc: "Build fluency in Bash scripting, systemd services, storage management, process diagnostics, and production server troubleshooting.",
  },
  {
    icon: BrainCircuit,
    title: "AI/ML & Data Infrastructure",
    tag: "EXPANSION TRACK",
    tagColor: "text-amber-400 bg-amber-500/10 border-amber-500/30",
    desc: "Upcoming hands-on labs covering MLOps pipelines, model serving runtimes, vector backends, and telemetry-driven anomaly detection.",
  },
];

const FALLBACK_TRACKS: TrackItem[] = [
  {
    slug: "ccna-200-301",
    title: "CCNA 200-301 V2 — Enterprise Networking & Security Labs",
    subtitle: "Full Certification-Aligned Practical Track",
    description:
      "Master IPv4/IPv6 subnetting, switching, dynamic routing, network security, and automation through guided modules and live containerized labs.",
    category: "Networking & Security",
    level: "Associate",
    module_count: 14,
    lab_count: 20,
  },
];

export default function HomePage() {
  const [tracks, setTracks] = useState<TrackItem[]>(FALLBACK_TRACKS);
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
        if (Array.isArray(data) && data.length > 0) {
          setTracks(data);
        } else if (data && Array.isArray(data.tracks) && data.tracks.length > 0) {
          setTracks(data.tracks);
        }
      })
      .catch(() => {
        // Keep fallback track seamlessly if endpoint requires auth
      });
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

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center">
              <Shield className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight block leading-none">
                CyberRange <span className="text-emerald-400">Learning Center</span>
              </span>
              <span className="text-[11px] text-slate-400 tracking-wide">
                Cloud • Networking • Security • Automation • AI Labs
              </span>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-7 text-sm text-slate-300">
            <a href="#domains" className="hover:text-emerald-400 transition">
              Subject Areas
            </a>
            <a href="#catalog" className="hover:text-emerald-400 transition">
              Course Catalog
            </a>
            <a href="#verify" className="hover:text-emerald-400 transition">
              Verify Credential
            </a>
            <a href="#partner" className="hover:text-emerald-400 transition">
              Academy Partner
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              href="/claim"
              className="hidden sm:inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:text-cyan-200 px-3 py-2 rounded-lg border border-cyan-500/30 bg-cyan-500/10 transition"
            >
              <KeyRound className="w-3.5 h-3.5" />
              Redeem Pass
            </Link>
            {isLoggedIn ? (
              <Link
                href="/dashboard/student"
                className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold px-4 py-2 rounded-lg text-sm transition"
              >
                Open Dashboard
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="text-sm font-medium text-slate-300 hover:text-white px-3 py-2 transition"
                >
                  Log In
                </Link>
                <Link
                  href="/register"
                  className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold px-4 py-2 rounded-lg text-sm transition"
                >
                  Start Free
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero Section */}
        <section className="relative overflow-hidden border-b border-slate-800/80">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(16,185,129,0.12),transparent_45%),radial-gradient(circle_at_bottom_left,rgba(6,182,212,0.10),transparent_45%)] pointer-events-none" />
          <div className="max-w-7xl mx-auto px-6 py-20 md:py-24 grid lg:grid-cols-12 gap-12 items-center relative">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold mb-6">
                <Sparkles className="w-3.5 h-3.5" />
                ZERO LOCAL VMs REQUIRED • INSTANT EPHEMERAL CLOUD SANDBOXES
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.1] mb-6">
                Build Real Infrastructure Skills.{" "}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-teal-300 to-cyan-400">
                  Prove Your Mastery.
                </span>
              </h1>

              <p className="text-slate-300 text-lg leading-relaxed max-w-2xl mb-8">
                Hands-on practical labs across{" "}
                <strong className="text-white">
                  Enterprise Networking, Cybersecurity, Cloud Native, Infrastructure Automation, and AI/ML Systems
                </strong>
                . Spin up isolated browser terminals in seconds—no expensive local hardware required.
              </p>

              <div className="flex flex-wrap items-center gap-4 mb-10">
                <Link
                  href="/register"
                  className="inline-flex items-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold px-7 py-3.5 rounded-xl transition shadow-lg shadow-emerald-500/20"
                >
                  Create Free Learner Account
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <a
                  href="#catalog"
                  className="inline-flex items-center gap-2 bg-slate-900 hover:bg-slate-800 border border-slate-700 text-white px-7 py-3.5 rounded-xl font-semibold transition"
                >
                  Explore Course Catalog
                </a>
              </div>

              <div className="flex flex-wrap items-center gap-6 text-xs text-slate-400">
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Immediate lab access after signup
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

            {/* Right Terminal Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl bg-slate-900/90 border border-slate-800 shadow-2xl overflow-hidden">
                <div className="px-4 py-3 bg-slate-950 border-b border-slate-800 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="w-3 h-3 rounded-full bg-rose-500/80" />
                    <span className="w-3 h-3 rounded-full bg-amber-500/80" />
                    <span className="w-3 h-3 rounded-full bg-emerald-500/80" />
                    <span className="ml-2 text-xs font-mono text-slate-400">
                      cyberrange-sandbox — bash / vtysh
                    </span>
                  </div>
                  <span className="text-[11px] font-mono text-emerald-400">
                    ● LIVE PTY
                  </span>
                </div>
                <div className="p-5 font-mono text-xs sm:text-sm space-y-2.5 text-slate-300 leading-relaxed">
                  <p className="text-slate-500">
                    # Ephemeral container provisioned in 1.8s
                  </p>
                  <p>
                    <span className="text-emerald-400">student@core-rtr1:~$</span>{" "}
                    vtysh -c &quot;show ip ospf neighbor&quot;
                  </p>
                  <p className="text-cyan-300 pl-2">
                    Neighbor ID &nbsp;&nbsp;Pri &nbsp;State &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Address
                    <br />
                    10.255.0.2 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;1 &nbsp;Full/DR &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;172.16.10.2
                  </p>
                  <p>
                    <span className="text-emerald-400">student@core-rtr1:~$</span>{" "}
                    python3 verify_bgp_policy.py
                  </p>
                  <p className="text-emerald-400 pl-2">
                    [PASS] OSPF Area 0 adjacency verified (+150 XP)
                    <br />
                    [PASS] Route-map prefix filtering active (+200 XP)
                  </p>
                </div>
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

        {/* Subject Areas / Engineering Domains */}
        <section id="domains" className="max-w-7xl mx-auto px-6 py-20">
          <div className="max-w-3xl mb-12">
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
              Multi-Domain Engineering Range
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight mt-2 mb-4">
              Explore Technical Subject Areas
            </h2>
            <p className="text-slate-400 text-base">
              CyberRange bridges foundational network engineering with modern cloud automation, security operations, and emerging AI infrastructure—so learners build full-stack operational competence.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {SUBJECT_DOMAINS.map((domain, i) => (
              <div
                key={i}
                className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 hover:border-emerald-500/40 transition flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-4">
                    <div className="p-2.5 rounded-xl bg-slate-800/80 text-emerald-400">
                      <domain.icon className="w-6 h-6" />
                    </div>
                    <span
                      className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full border ${domain.tagColor}`}
                    >
                      {domain.tag}
                    </span>
                  </div>
                  <h3 className="text-lg font-bold text-white mb-2">
                    {domain.title}
                  </h3>
                  <p className="text-sm text-slate-400 leading-relaxed">
                    {domain.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Live Course Catalog */}
        <section
          id="catalog"
          className="border-y border-slate-800/80 bg-slate-900/30 py-20"
        >
          <div className="max-w-7xl mx-auto px-6">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-12">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">
                  Certification-Aligned Pathways
                </span>
                <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight mt-2">
                  Active Learning Tracks
                </h2>
              </div>
              <Link
                href="/register"
                className="inline-flex items-center gap-2 text-sm font-semibold text-emerald-400 hover:text-emerald-300"
              >
                Start with a free account
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>

            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {tracks.map((track, idx) => (
                <div
                  key={track.slug || idx}
                  className="rounded-2xl bg-slate-900 border border-slate-800 p-6 flex flex-col justify-between hover:border-cyan-500/40 transition"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 text-xs mb-4">
                      <span className="px-2.5 py-1 rounded-md bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 font-medium">
                        {track.category || "Infrastructure & Security"}
                      </span>
                      <span className="text-slate-400 font-medium">
                        {track.level || "Self-Paced + Labs"}
                      </span>
                    </div>

                    <h3 className="text-xl font-bold text-white mb-2">
                      {track.title}
                    </h3>
                    {track.subtitle && (
                      <p className="text-xs font-medium text-emerald-400 mb-3">
                        {track.subtitle}
                      </p>
                    )}
                    <p className="text-sm text-slate-400 leading-relaxed mb-6">
                      {track.description ||
                        "Structured curriculum paired with interactive containerized lab environments and automated verification."}
                    </p>
                  </div>

                  <div>
                    <div className="flex items-center gap-4 text-xs text-slate-400 border-t border-slate-800 pt-4 mb-4">
                      <span className="flex items-center gap-1.5">
                        <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
                        {track.module_count ?? 14} Modules
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Layers className="w-3.5 h-3.5 text-cyan-400" />
                        {track.lab_count ?? 20} Hands-On Labs
                      </span>
                    </div>

                    <div className="flex items-center gap-2.5">
                      <Link
                        href="/register"
                        className="flex-1 text-center bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold py-2.5 px-4 rounded-xl text-sm transition"
                      >
                        Enroll Now
                      </Link>
                      <Link
                        href="/claim"
                        className="text-center bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium py-2.5 px-3.5 rounded-xl text-sm transition"
                      >
                        Redeem Pass
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Public Credential Verification Section */}
        <section id="verify" className="max-w-7xl mx-auto px-6 py-20">
          <div className="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-900 to-slate-950 border border-slate-800 p-8 md:p-12 grid lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-6">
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

            <div className="lg:col-span-6">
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
                    placeholder="Enter Certificate ID (e.g., CR-2026-XXXX)"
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
                      <span>Verified Authentic Credential ({verifyResult.status || "ACTIVE"})</span>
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
                      <span className="text-slate-400 block text-[11px]">Awarded To</span>
                      <strong className="text-sm text-white">{verifyResult.certificate.recipient_name}</strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[11px]">Credential Earned</span>
                      <strong className="text-white">{verifyResult.certificate.credential_title}</strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[11px]">Issued &amp; Signed By</span>
                      <span>
                        {verifyResult.certificate.instructor_name} • {verifyResult.certificate.academy_name}
                        {verifyResult.delivery_partner ? ` (${verifyResult.delivery_partner})` : ""}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[11px]">Date &amp; Assessment Score</span>
                      <span>
                        {verifyResult.certificate.issued_at
                          ? new Date(verifyResult.certificate.issued_at).toLocaleDateString("en-US", {
                              year: "numeric",
                              month: "short",
                              day: "numeric",
                            })
                          : "Verified"}{" "}
                        •{" "}
                        <strong className="text-emerald-400">
                          {verifyResult.certificate.score}/{verifyResult.certificate.max_points} pts
                        </strong>
                      </span>
                    </div>
                  </div>

                  {verifyResult.entailment && (
                    <div className="pt-2 border-t border-slate-800/80 space-y-1.5">
                      <span className="text-slate-400 block text-[11px]">What Was Entailed</span>
                      <p className="text-slate-300 leading-relaxed">{verifyResult.entailment.summary}</p>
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

        {/* Training Academy & Partner Strip */}
        <section
          id="partner"
          className="border-t border-slate-800/80 bg-slate-900/40 py-16"
        >
          <div className="max-w-7xl mx-auto px-6 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-8">
            <div className="max-w-2xl">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-400 mb-2">
                <Globe className="w-4 h-4" />
                Official Delivery &amp; Cohort Partner
              </div>
              <h3 className="text-2xl font-bold text-white mb-2">
                Enrolling Through Nexus Pro Solutions?
              </h3>
              <p className="text-sm text-slate-400 leading-relaxed">
                Students enrolling via our authorized training partner{" "}
                <strong className="text-slate-200">Nexus Pro Solutions</strong>{" "}
                receive guided mentorship, exam readiness workshops, and instant enrollment pass keys that unlock full CyberRange lab access in one click.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <a
                href="https://nexus-ke.vercel.app"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-white font-semibold px-5 py-3 rounded-xl text-sm transition"
              >
                Visit Nexus Pro Solutions
                <ExternalLink className="w-4 h-4" />
              </a>
              <Link
                href="/claim"
                className="inline-flex items-center gap-2 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold px-5 py-3 rounded-xl text-sm transition"
              >
                Redeem Enrollment Pass
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* NetAcad-Style Structured Footer */}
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
            <h4 className="text-white font-semibold mb-3">Learning Pathways</h4>
            <ul className="space-y-2">
              <li>
                <a href="#domains" className="hover:text-emerald-400 transition">
                  Enterprise Networking
                </a>
              </li>
              <li>
                <a href="#domains" className="hover:text-emerald-400 transition">
                  Cybersecurity &amp; SOC
                </a>
              </li>
              <li>
                <a href="#domains" className="hover:text-emerald-400 transition">
                  Infrastructure Automation
                </a>
              </li>
              <li>
                <a href="#domains" className="hover:text-emerald-400 transition">
                  Cloud Native &amp; AI/ML Labs
                </a>
              </li>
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
                <Link href="/claim" className="hover:text-emerald-400 transition">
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
            <p>Ephemeral Container Sandbox Infrastructure • Verified Credential Registry</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
