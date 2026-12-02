"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { AcademyLogo } from "@/components/AcademyLogo";

interface UserProfile {
  full_name: string;
  email: string;
  role: string;
  xp_points: number;
}

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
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

  const dashboardHref =
    user?.role === "ADMIN"
      ? "/dashboard/admin"
      : user?.role === "INSTRUCTOR"
      ? "/dashboard/instructor"
      : "/dashboard/student";

  const handleLogout = () => {
    localStorage.removeItem("cr_token");
    localStorage.removeItem("cr_user");
    setUser(null);
    router.push("/login");
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800 bg-slate-950/90 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <Link href={dashboardHref} className="flex items-center gap-2 font-bold text-slate-100">
            <AcademyLogo size={30} />
            <span className="tracking-tight">CyberRange <span className="text-emerald-400">Academy</span></span>
          </Link>
          <nav className="hidden sm:flex items-center gap-4 text-sm">
            <Link
              href={dashboardHref}
              className={`px-2.5 py-1 rounded-md transition ${
                pathname?.startsWith("/dashboard")
                  ? "bg-slate-800 text-emerald-400 font-medium"
                  : "text-slate-400 hover:text-slate-100"
              }`}
            >
              Dashboard
            </Link>
            <Link
              href="/profile"
              className={`px-2.5 py-1 rounded-md transition ${
                pathname === "/profile"
                  ? "bg-slate-800 text-emerald-400 font-medium"
                  : "text-slate-400 hover:text-slate-100"
              }`}
            >
              Profile &amp; Settings
            </Link>
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {user && (
            <div className="hidden md:flex items-center gap-2 text-xs">
              <span className="text-slate-300 font-medium">{user.full_name}</span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-semibold">
                {user.role}
              </span>
            </div>
          )}
          <Link
            href="/profile"
            className="sm:hidden text-xs px-2.5 py-1.5 rounded-lg border border-slate-700 text-slate-200 hover:bg-slate-800"
          >
            Profile
          </Link>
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
