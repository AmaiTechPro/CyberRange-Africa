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
} from "lucide-react";

interface UserProfile {
  full_name: string;
  email: string;
  role: string;
  xp_points: number;
  plan_tier?: string;
}

function NavbarContent() {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const isPublicPage =
    pathname === "/" ||
    pathname === "/login" ||
    pathname === "/register" ||
    pathname?.startsWith("/verify");

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname, searchParams]);

  useEffect(() => {
    const onClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  useEffect(() => {
    if (isPublicPage) return;
    const token = typeof window !== "undefined" ? localStorage.getItem("cr_token") : null;
    if (!token) {
      router.push("/login");
      return;
    }
    api
      .get("/auth/me")
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem("cr_token");
        router.push("/login");
      });
  }, [pathname, isPublicPage, router]);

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
    { key: "audit", label: "Security Audit" },
  ];

  return (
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

          {isAdmin ? (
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
                {isInstructor ? "Faculty Console" : "Lab Sandbox"}
              </Link>
            </nav>
          )}
        </div>

        <div className="relative shrink-0" ref={menuRef}>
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
                  <span>{isAdmin ? "Admin Control Plane" : isInstructor ? "Instructor Studio" : "My Learning & Lab Sandbox"}</span>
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
    </header>
  );
}

export default function Navbar() {
  return (
    <Suspense fallback={<header className="sticky top-0 z-40 h-14 border-b border-slate-800 bg-slate-950/90" />}>
      <NavbarContent />
    </Suspense>
  );
}
