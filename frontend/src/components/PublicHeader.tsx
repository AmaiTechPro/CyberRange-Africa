"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Shield, KeyRound, Menu, X } from "lucide-react";

export default function PublicHeader() {
  const pathname = usePathname();
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const token =
      typeof window !== "undefined" ? localStorage.getItem("cr_token") : null;
    setIsLoggedIn(Boolean(token));
  }, []);

  const isHome = pathname === "/";
  const navLinks = [
    { label: "Home", href: "/", active: pathname === "/" },
    { label: "Academic Tracks", href: isHome ? "#domains" : "/#domains", active: false },
    { label: "Course Catalog", href: isHome ? "#catalog" : "/#catalog", active: false },
    { label: "Plans & Pricing", href: "/pricing", active: pathname === "/pricing" },
    { label: "Verify Credential", href: isHome ? "#verify" : "/#verify", active: Boolean(pathname?.startsWith("/verify")) },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center">
            <Shield className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight block leading-none text-white">
              CyberRange <span className="text-emerald-400">Learning Center</span>
            </span>
            <span className="text-[11px] text-slate-400 tracking-wide">
              Networking • Security • Automation • Cloud • AI Academy
            </span>
          </div>
        </Link>

        <nav className="hidden lg:flex items-center gap-6 text-sm text-slate-300">
          {navLinks.map((item) => (
            <Link
              key={item.label}
              href={item.href}
              className={`transition ${
                item.active
                  ? "text-emerald-400 font-semibold"
                  : "hover:text-emerald-400 text-slate-300"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <Link
            href="/enrol/claim"
            className="hidden sm:inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:text-cyan-200 px-3 py-2 rounded-lg border border-cyan-500/30 bg-cyan-500/10 transition"
          >
            <KeyRound className="w-3.5 h-3.5" />
            Redeem Pass
          </Link>
          {isLoggedIn ? (
            <Link
              href="/dashboard/student"
              className="bg-slate-900/70 hover:bg-slate-800/80 text-emerald-300/90 hover:text-emerald-200 font-medium px-3.5 py-1.5 rounded-lg text-xs sm:text-sm border border-emerald-500/30 transition"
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
                className="bg-slate-900/70 hover:bg-slate-800/80 text-emerald-300/90 hover:text-emerald-200 font-medium px-3.5 py-1.5 rounded-lg text-xs sm:text-sm border border-emerald-500/30 transition"
              >
                Start Free
              </Link>
            </>
          )}
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="lg:hidden p-2 rounded-lg border border-slate-800 text-slate-300 hover:text-white"
            aria-label="Toggle navigation"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="lg:hidden border-t border-slate-800 bg-slate-950 px-6 py-4 space-y-3">
          {navLinks.map((item) => (
            <Link
              key={item.label}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={`block text-sm py-1.5 ${
                item.active ? "text-emerald-400 font-semibold" : "text-slate-300 hover:text-white"
              }`}
            >
              {item.label}
            </Link>
          ))}
          <Link
            href="/enrol/claim"
            onClick={() => setMobileOpen(false)}
            className="block text-sm py-1.5 text-cyan-300 hover:text-cyan-200"
          >
            Redeem Access Pass
          </Link>
        </div>
      )}
    </header>
  );
}
