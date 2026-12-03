"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { AcademyLogo } from "@/components/AcademyLogo";

interface UserProfile {
  full_name: string;
  email: string;
  role: string;
  xp_points: number;
}

function NavbarContent() {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [user, setUser] = useState<UserProfile | null>(null);

  const isPublicPage = pathname === "/" || pathname === "/login" || pathname === "/register" || pathname?.startsWith("/verify");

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
    router.push("/login");
  };

  const adminTabs = [
    { key: "overview", label: "Control Plane" },
    { key: "faculty", label: "Faculty & Tracks" },
    { key: "catalog", label: "Course Catalog" },
    { key: "audit", label: "Security Audit" },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800 bg-slate-950/90 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <Link href={isAdmin ? "/dashboard/admin?tab=overview" : "/academy"} className="flex items-center gap-2 font-bold text-slate-100">
            <AcademyLogo size={30} />
            <span className="tracking-tight">
              CyberRange <span className="text-emerald-400">{isAdmin ? "Governance" : "Learning Center"}</span>
            </span>
          </Link>

          {isAdmin ? (
            <nav className="hidden md:flex items-center gap-2 text-xs">
              {adminTabs.map((t) => {
                const isActive = pathname === "/dashboard/admin" && activeAdminTab === t.key;
                return (
                  <Link
                    key={t.key}
                    href={`/dashboard/admin?tab=${t.key}`}
                    className={`px-2.5 py-1.5 rounded-md transition ${
                      isActive
                        ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                        : "text-slate-300 hover:text-white"
                    }`}
                  >
                    {t.label}
                  </Link>
                );
              })}
            </nav>
          ) : (
            <nav className="hidden md:flex items-center gap-2 text-xs">
              <Link
                href="/academy"
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname === "/academy" || pathname?.startsWith("/academy/module")
                    ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                    : "text-slate-300 hover:text-white"
                }`}
              >
                Academic Tracks
              </Link>
              <Link
                href="/academy/troubleshooting"
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname === "/academy/troubleshooting"
                    ? "bg-amber-500/15 text-amber-300 font-semibold"
                    : "text-slate-400 hover:text-slate-100"
                }`}
              >
                Troubleshoot
              </Link>
              <Link
                href="/academy/capstone"
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname === "/academy/capstone"
                    ? "bg-emerald-500/15 text-emerald-400 font-semibold"
                    : "text-slate-400 hover:text-slate-100"
                }`}
              >
                Capstone
              </Link>
              <Link
                href="/academy/leaderboard"
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname === "/academy/leaderboard"
                    ? "bg-slate-800 text-amber-400 font-semibold"
                    : "text-slate-400 hover:text-slate-100"
                }`}
              >
                Leaderboard
              </Link>
              <Link
                href={dashboardHref}
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname?.startsWith("/dashboard")
                    ? "bg-slate-800 text-emerald-400 font-medium"
                    : "text-slate-400 hover:text-slate-100"
                }`}
              >
                {isInstructor ? "Faculty Console" : "Lab Sandbox"}
              </Link>
              <Link
                href="/profile"
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname === "/profile"
                    ? "bg-slate-800 text-emerald-400 font-medium"
                    : "text-slate-400 hover:text-slate-100"
                }`}
              >
                Credentials
              </Link>
              <Link
                href="/pricing"
                className={`px-2.5 py-1.5 rounded-md transition ${
                  pathname === "/pricing"
                    ? "bg-amber-500/15 text-amber-300 font-semibold"
                    : "text-amber-400/90 hover:text-amber-300"
                }`}
              >
                Plans &amp; Pricing
              </Link>
            </nav>
          )}
        </div>

        <div className="flex items-center gap-3">
          {user && (
            <div className="hidden lg:flex items-center gap-2 text-xs">
              <span className="text-slate-300 font-medium">{user.full_name}</span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-semibold uppercase">
                {user.role}
              </span>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 hover:bg-rose-500/20 transition"
          >
            Sign Out
          </button>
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
