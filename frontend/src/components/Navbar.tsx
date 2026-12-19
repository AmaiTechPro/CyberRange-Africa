"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { AcademyLogo } from "@/components/AcademyLogo";
import {
  User as UserIcon,
  Award,
  FileText,
  CreditCard,
  LogOut,
  ChevronDown,
  LayoutDashboard,
  Sparkles,
  Bell,
  KeyRound,
  CheckCircle2,
  ArrowRight,
  ShieldCheck,
  MailWarning,
  Send,
  X,
} from "lucide-react";

interface UserProfile {
  full_name: string;
  email: string;
  role: string;
  xp_points: number;
  plan_tier?: string;
  email_verified?: boolean;
}

interface PendingGrantItem {
  grant_id: string;
  external_order_id: string;
  course_slug: string;
  course_title: string;
  route_path: string;
  track_slug: string;
  duration_days: number;
  bonus_compute_minutes: number;
  expires_at: string;
}

function NavbarContent() {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [pendingGrants, setPendingGrants] = useState<PendingGrantItem[]>([]);
  const [selectedGrant, setSelectedGrant] = useState<PendingGrantItem | null>(null);
  const [activating, setActivating] = useState(false);
  const [activateError, setActivateError] = useState<string | null>(null);
  const [activateSuccess, setActivateSuccess] = useState<any>(null);
  const [sendingVerify, setSendingVerify] = useState(false);
  const [verifyNotice, setVerifyNotice] = useState<string | null>(null);
  const [planAlert, setPlanAlert] = useState<{ tierName: string; exhausted: boolean } | null>(null);

  const menuRef = useRef<HTMLDivElement>(null);
  const notifRef = useRef<HTMLDivElement>(null);

  const isPublicPage =
    (pathname === "/" ||
    pathname === "/login" ||
    pathname === "/register" ||
    pathname === "/forgot-password" ||
    pathname === "/reset-password" ||
    pathname === "/verify-email" ||
    pathname?.startsWith("/verify/")) || pathname === "/pricing" || pathname?.startsWith("/pricing/") || pathname?.startsWith("/verify") || pathname?.startsWith("/claim") || pathname?.startsWith("/enrol/claim");

  const isClaimPage = Boolean(pathname?.startsWith("/enrol/claim") || pathname?.startsWith("/claim"));

  useEffect(() => {
    setMenuOpen(false);
    setNotifOpen(false);
  }, [pathname, searchParams]);

  useEffect(() => {
    const onClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) {
        setNotifOpen(false);
      }
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  const loadPendingActions = () => {
    api
      .get("/nexus/pending")
      .then((res) => setPendingGrants(res.data?.pending_grants || []))
      .catch(() => {});
  };

  useEffect(() => {
    if (isPublicPage) return;
    const token = typeof window !== "undefined" ? localStorage.getItem("cr_token") : null;
    if (!token) {
      if (!isClaimPage) {
        router.push("/login");
      }
      return;
    }
    api
      .get("/auth/me")
      .then((res) => {
        setUser(res.data);
        loadPendingActions();
      })
      .catch(() => {
        localStorage.removeItem("cr_token");
        if (!isClaimPage) {
          router.push("/login");
        }
      });
  }, [pathname, isPublicPage, isClaimPage, router]);

  useEffect(() => {
    if (!user || user.role === "admin" || user.role === "instructor") {
      setPlanAlert(null);
      return;
    }
    api
      .get("/billing/plans")
      .then((res) => {
        const ent = res.data?.entitlement;
        if (!ent || ent.is_unlimited || !ent.quota_minutes) {
          setPlanAlert(null);
          return;
        }
        const ratio = Number(ent.remaining_minutes || 0) / Math.max(1, Number(ent.quota_minutes));
        if (ratio <= 0.2) {
          setPlanAlert({
            tierName: ent.tier_name || "Explorer",
            exhausted: Number(ent.remaining_minutes || 0) <= 0,
          });
        } else {
          setPlanAlert(null);
        }
      })
      .catch(() => {});
  }, [user, pathname]);

  if (isPublicPage) return null;

  const role = (user?.role || "").toLowerCase();
  const isAdmin = role === "admin";
  const isInstructor = role === "instructor";
  const activeAdminTab = searchParams?.get("tab") || "overview";

  const dashboardHref = isAdmin
    ? "/dashboard/admin?tab=overview"
    : isInstructor
    ? "/dashboard/instructor"
    : "/dashboard/student";

  const handleLogout = () => {
    localStorage.removeItem("cr_token");
    localStorage.removeItem("cr_user");
    setUser(null);
    setMenuOpen(false);
    router.push("/login");
  };

  const handleActivateGrant = async (grant: PendingGrantItem) => {
    setActivating(true);
    setActivateError(null);
    try {
      const res = await api.post("/nexus/claim-by-id", { grant_id: grant.grant_id });
      setActivateSuccess(res.data);
      setPendingGrants((prev) => prev.filter((g) => g.grant_id !== grant.grant_id));
      if (typeof window !== "undefined") {
        sessionStorage.removeItem("cr_pending_claim_url");
      }
    } catch (err: any) {
      setActivateError(err?.response?.data?.detail || "Unable to activate course pass.");
    } finally {
      setActivating(false);
    }
  };

  const initials = (user?.full_name || "U")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");

  const adminTabs = [
    { key: "overview", label: "Control Plane" },
    { key: "faculty", label: "Faculty & Tracks" },
    { key: "catalog", label: "Course Catalog" },
    { key: "revenue", label: "Revenue & Ledger" },
    { key: "vouchers", label: "Promo Vouchers" },
    { key: "invites", label: "Invites & Announcements" },
    { key: "audit", label: "Security Audit" },
  ];

  const needsEmailVerification = Boolean(user && user.email_verified === false);
  const actionCount = pendingGrants.length + (needsEmailVerification ? 1 : 0) + (planAlert ? 1 : 0);

  const handleResendVerificationFromBell = async () => {
    setSendingVerify(true);
    setVerifyNotice(null);
    try {
      const res = await api.post("/auth/resend-verification");
      setVerifyNotice(res.data?.message || "Verification link sent to your email.");
    } catch (err: any) {
      setVerifyNotice(err?.response?.data?.detail || "Unable to send verification email.");
    } finally {
      setSendingVerify(false);
    }
  };

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-slate-800 bg-slate-950/95 backdrop-blur">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          <div className="flex items-center gap-5 min-w-0">
            <Link
              href={isAdmin ? "/dashboard/admin?tab=overview" : "/academy"}
              className="flex items-center gap-2.5 font-bold text-slate-100 whitespace-nowrap shrink-0"
            >
              <AcademyLogo size={28} />
              <span className="tracking-tight text-sm sm:text-base">
                CyberRange <span className="text-emerald-400">{isAdmin ? "Governance" : "Learning Center"}</span>
              </span>
            </Link>

            {user && (
              isAdmin ? (
                <nav className="hidden md:flex items-center gap-1.5 text-xs">
                  {adminTabs.map((t) => {
                    const isActive = pathname === "/dashboard/admin" && activeAdminTab === t.key;
                    return (
                      <Link
                        key={t.key}
                        href={`/dashboard/admin?tab=${t.key}`}
                        className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                          isActive
                            ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                            : "text-slate-300 hover:text-white hover:bg-slate-900"
                        }`}
                      >
                        {t.label}
                      </Link>
                    );
                  })}
                </nav>
              ) : (
                <nav className="hidden md:flex items-center gap-1.5 text-xs">
                  <Link
                    href="/academy"
                    className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                      pathname === "/academy" || pathname?.startsWith("/academy/ccna") || pathname?.startsWith("/academy/v1")
                        ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                        : "text-slate-300 hover:text-white hover:bg-slate-900"
                    }`}
                  >
                    Academic Tracks
                  </Link>
                  <Link
                    href="/academy/troubleshooting"
                    className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                      pathname === "/academy/troubleshooting"
                        ? "bg-amber-500/15 text-amber-300 font-semibold"
                        : "text-slate-400 hover:text-slate-100 hover:bg-slate-900"
                    }`}
                  >
                    Troubleshoot
                  </Link>
                  <Link
                    href="/academy/capstone"
                    className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                      pathname === "/academy/capstone"
                        ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                        : "text-slate-400 hover:text-slate-100 hover:bg-slate-900"
                    }`}
                  >
                    Capstone
                  </Link>
                  <Link
                    href="/academy/leaderboard"
                    className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                      pathname === "/academy/leaderboard"
                        ? "bg-slate-800 text-amber-400 font-semibold"
                        : "text-slate-400 hover:text-slate-100 hover:bg-slate-900"
                    }`}
                  >
                    Leaderboard
                  </Link>
                  <Link
                    href="/design-studio"
                    className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                      pathname === "/design-studio"
                        ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                        : "text-slate-400 hover:text-slate-100 hover:bg-slate-900"
                    }`}
                  >
                    Design Studio
                  </Link>
                  <Link
                    href={dashboardHref}
                    className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition ${
                      pathname?.startsWith("/dashboard")
                        ? "bg-slate-800 text-emerald-400 font-semibold"
                        : "text-slate-400 hover:text-slate-100 hover:bg-slate-900"
                    }`}
                  >
                    {isInstructor ? "Faculty Console" : "Learning Workspace"}
                  </Link>
                </nav>
              )
            )}
          </div>

          {user ? (
            <div className="flex items-center gap-2.5 shrink-0">
              {/* Action Notification Bell */}
              <div className="relative" ref={notifRef}>
                <button
                  type="button"
                  onClick={() => setNotifOpen((prev) => !prev)}
                  aria-label="Notifications and Pending Actions"
                  className={`relative p-2 rounded-full border transition ${
                    actionCount > 0
                      ? "border-cyan-500/50 bg-cyan-500/10 text-cyan-300 hover:bg-cyan-500/20"
                      : "border-slate-800 bg-slate-900/90 text-slate-400 hover:text-white hover:border-slate-700"
                  }`}
                >
                  <Bell className="w-4 h-4" />
                  {actionCount > 0 && (
                    <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-emerald-500 text-slate-950 font-extrabold text-[10px] flex items-center justify-center shadow">
                      {actionCount}
                    </span>
                  )}
                </button>

                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl overflow-hidden z-50">
                    <div className="px-4 py-3 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between">
                      <span className="text-xs font-bold uppercase tracking-wider text-slate-200">
                        Action Notifications
                      </span>
                      {actionCount > 0 && (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[10px] font-bold">
                          {actionCount} Action Required
                        </span>
                      )}
                    </div>

                    <div className="max-h-96 overflow-y-auto divide-y divide-slate-800/80">
                      {planAlert && (
                        <div className="p-4 bg-emerald-500/5 space-y-2.5">
                          <div className="flex items-start gap-3">
                            <div className="w-8 h-8 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-300 flex items-center justify-center shrink-0 mt-0.5">
                              <Sparkles className="w-4 h-4" />
                            </div>
                            <div className="min-w-0 flex-1 space-y-1">
                              <div className="text-[10px] font-bold uppercase tracking-wider text-amber-400">
                                {planAlert.exhausted ? "Sandbox Preview Complete" : "Workspace Allowance Notice"}
                              </div>
                              <div className="text-xs font-bold text-white">
                                {planAlert.exhausted
                                  ? `Your ${planAlert.tierName} trial lab allowance is complete`
                                  : `You have used most of your ${planAlert.tierName} lab allowance`}
                              </div>
                              <p className="text-[11px] text-slate-300 leading-snug">
                                Upgrade to an Academic Track Pass or CyberRange Pro for extended multi-node labs and verified certificates.
                              </p>
                            </div>
                          </div>
                          <Link
                            href="/pricing"
                            onClick={() => setNotifOpen(false)}
                            className="w-full py-2 px-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-[11px] inline-flex items-center justify-center gap-1.5 transition"
                          >
                            View Plans &amp; Upgrade
                          </Link>
                        </div>
                      )}

                      {needsEmailVerification && (
                        <div className="p-4 bg-amber-500/5 space-y-2.5">
                          <div className="flex items-start gap-3">
                            <div className="w-8 h-8 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-300 flex items-center justify-center shrink-0 mt-0.5">
                              <MailWarning className="w-4 h-4" />
                            </div>
                            <div className="min-w-0 flex-1 space-y-1">
                              <div className="text-[10px] font-bold uppercase tracking-wider text-amber-400">
                                Verify Email Address
                              </div>
                              <div className="text-xs font-bold text-white">Unlock Official Certificates</div>
                              <p className="text-[11px] text-slate-300 leading-snug">
                                You can continue studying and running labs. Verify <span className="font-mono text-amber-200">{user?.email}</span> to unlock official PDF certificates &amp; password recovery.
                              </p>
                            </div>
                          </div>
                          {verifyNotice && (
                            <div className="text-[11px] text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-2.5 py-1.5">
                              {verifyNotice}
                            </div>
                          )}
                          <button
                            type="button"
                            onClick={handleResendVerificationFromBell}
                            disabled={sendingVerify}
                            className="w-full py-2 px-3 rounded-xl bg-amber-400 hover:bg-amber-300 disabled:opacity-50 text-slate-950 font-extrabold text-[11px] inline-flex items-center justify-center gap-1.5 transition"
                          >
                            <Send className="w-3.5 h-3.5" />
                            {sendingVerify ? "Sending Verification Email..." : "Send Verification Link"}
                          </button>
                        </div>
                      )}

                      {actionCount === 0 ? (
                        <div className="p-6 text-center text-xs text-slate-400 space-y-1">
                          <p className="font-semibold text-slate-300">All caught up!</p>
                          <p>No pending course activations or account actions right now.</p>
                        </div>
                      ) : (
                        pendingGrants.map((g) => (
                          <button
                            key={g.grant_id}
                            type="button"
                            onClick={() => {
                              setNotifOpen(false);
                              setActivateError(null);
                              setActivateSuccess(null);
                              setSelectedGrant(g);
                            }}
                            className="w-full text-left p-4 hover:bg-slate-900/90 transition flex items-start gap-3"
                          >
                            <div className="w-8 h-8 rounded-xl bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 flex items-center justify-center shrink-0 mt-0.5">
                              <KeyRound className="w-4 h-4" />
                            </div>
                            <div className="min-w-0 flex-1 space-y-1">
                              <div className="flex items-center justify-between gap-2">
                                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                                  Enrolment Pass Ready
                                </span>
                                <span className="text-[10px] font-mono text-slate-400">
                                  Full Lab + Theory Access
                                </span>
                              </div>
                              <div className="text-xs font-bold text-white truncate">{g.course_title}</div>
                              <p className="text-[11px] text-slate-400 leading-snug">
                                Click here to review and unlock your {g.duration_days}-day course access.
                              </p>
                            </div>
                          </button>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* User Profile Dropdown */}
              <div className="relative" ref={menuRef}>
                <button
                  type="button"
                  onClick={() => setMenuOpen((prev) => !prev)}
                  className="flex items-center gap-2.5 pl-2 pr-3 py-1.5 rounded-full border border-slate-800 bg-slate-900/90 hover:border-slate-700 hover:bg-slate-900 transition"
                >
                  <span className="w-7 h-7 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 font-bold text-xs flex items-center justify-center">
                    {initials}
                  </span>
                  <div className="hidden sm:flex flex-col text-left leading-tight">
                    <span className="text-xs font-semibold text-slate-100 max-w-[140px] truncate">
                      {user?.full_name || "Account"}
                    </span>
                    <span className="text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
                      {user?.role || "STUDENT"}
                    </span>
                  </div>
                  <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform ${menuOpen ? "rotate-180" : ""}`} />
                </button>

                {menuOpen && (
                  <div className="absolute right-0 mt-2 w-72 rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl overflow-hidden z-50">
                    <div className="px-4 py-3.5 bg-slate-900/80 border-b border-slate-800 flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <div className="text-sm font-bold text-white truncate">{user?.full_name}</div>
                        <div className="text-xs text-slate-400 truncate">{user?.email}</div>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[10px] font-bold uppercase shrink-0">
                        {user?.role}
                      </span>
                    </div>

                    <div className="p-2 space-y-1 text-xs">
                      <Link
                        href={dashboardHref}
                        className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-slate-200 hover:bg-slate-900 transition"
                      >
                        <LayoutDashboard className="w-4 h-4 text-emerald-400" />
                        <span>{isAdmin ? "Admin Control Plane" : isInstructor ? "Instructor Studio" : "My Courses & Lab Workspace"}</span>
                      </Link>

                      <Link
                        href="/profile?tab=profile"
                        className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-slate-200 hover:bg-slate-900 transition"
                      >
                        <UserIcon className="w-4 h-4 text-sky-400" />
                        <span>Profile &amp; Security Settings</span>
                      </Link>

                      <Link
                        href="/profile?tab=credentials"
                        className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-slate-200 hover:bg-slate-900 transition"
                      >
                        <Award className="w-4 h-4 text-amber-400" />
                        <span>Badges &amp; Certificates</span>
                      </Link>

                      <Link
                        href="/profile?tab=transcript"
                        className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-slate-200 hover:bg-slate-900 transition"
                      >
                        <FileText className="w-4 h-4 text-purple-400" />
                        <span>Academic Transcript</span>
                      </Link>

                      {!isAdmin && (
                        <Link
                          href="/pricing"
                          className="flex items-center justify-between px-3 py-2 rounded-xl text-amber-300 hover:bg-amber-500/10 transition"
                        >
                          <span className="flex items-center gap-2.5 font-semibold">
                            <CreditCard className="w-4 h-4 text-amber-400" />
                            <span>Plans &amp; Billing</span>
                          </span>
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/15 text-[10px] font-bold uppercase">
                            <Sparkles className="w-2.5 h-2.5" /> {user?.plan_tier || "Explorer"}
                          </span>
                        </Link>
                      )}
                    </div>

                    <div className="p-2 border-t border-slate-800 bg-slate-900/40">
                      <button
                        type="button"
                        onClick={handleLogout}
                        className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-semibold text-rose-400 hover:bg-rose-500/15 transition"
                      >
                        <LogOut className="w-4 h-4" />
                        <span>Sign Out</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="flex items-center gap-2 text-xs">
              <Link
                href="/login"
                className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 font-semibold transition"
              >
                Sign In
              </Link>
            </div>
          )}
        </div>
      </header>

      {/* One-Click Pending Pass Activation Modal */}
      {selectedGrant && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="max-w-md w-full rounded-2xl border border-cyan-500/40 bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 flex items-center justify-center">
                  <KeyRound className="w-4 h-4" />
                </div>
                <div>
                  <div className="text-[11px] font-bold uppercase tracking-wider text-cyan-300">
                    Nexus Pro Solutions Pass
                  </div>
                  <h3 className="text-base font-extrabold text-white">{selectedGrant.course_title}</h3>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelectedGrant(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {activateSuccess ? (
              <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/30 p-4 space-y-3">
                <div className="flex items-center gap-2 text-emerald-400 font-bold text-sm">
                  <CheckCircle2 className="w-5 h-5" /> Course Access Unlocked!
                </div>
                <p className="text-xs text-slate-200 leading-relaxed">{activateSuccess.message}</p>
                <button
                  type="button"
                  onClick={() => {
                    const dest = activateSuccess.route_path || selectedGrant.route_path || "/academy/ccna-v2";
                    setSelectedGrant(null);
                    router.push(dest);
                  }}
                  className="w-full py-2.5 rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 border border-emerald-400/40 font-extrabold text-xs inline-flex items-center justify-center gap-2 transition"
                >
                  Open Course Workspace <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <>
                <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-3.5 space-y-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Student Account:</span>
                    <span className="font-mono text-white">{user?.email}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Lab Compute Included:</span>
                    <span className="font-bold text-emerald-400">
                      Full Course, Guided Labs & Certificate Access
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Access Window:</span>
                    <span className="font-semibold text-slate-200">{selectedGrant.duration_days} Days</span>
                  </div>
                </div>

                {activateError && (
                  <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-3 text-xs text-rose-300">
                    {activateError}
                  </div>
                )}

                <div className="flex gap-2.5 pt-1">
                  <button
                    type="button"
                    onClick={() => setSelectedGrant(null)}
                    className="flex-1 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs transition"
                  >
                    Later
                  </button>
                  <button
                    type="button"
                    onClick={() => handleActivateGrant(selectedGrant)}
                    disabled={activating}
                    className="flex-1 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-1.5 transition"
                  >
                    <ShieldCheck className="w-4 h-4" />
                    {activating ? "Activating..." : "Activate Now"}
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </>
  );
}

export default function Navbar() {
  return (
    <Suspense fallback={<header className="sticky top-0 z-40 h-14 border-b border-slate-800 bg-slate-950/90" />}>
      <NavbarContent />
    </Suspense>
  );
}
