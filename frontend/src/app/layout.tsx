// frontend/src/app/layout.tsx
import "./globals.css";
import type { Metadata } from "next";
import Navbar from "@/components/Navbar";
import { CurriculumAccessGuard } from "@/components/CurriculumAccessGuard";

export const metadata: Metadata = {
  title: "CyberRange Learning Center | Global Cloud Networking & Cybersecurity Labs",
  description: "Browser-based ephemeral labs for Networking, Cybersecurity, Linux, DevOps, and SOC Analysts across Africa.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="bg-slate-950 text-slate-100 min-h-screen antialiased selection:bg-emerald-500 selection:text-slate-950">
        <Navbar />
        <CurriculumAccessGuard />
        {children}
      </body>
    </html>
  );
}
