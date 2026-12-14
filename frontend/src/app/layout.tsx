// frontend/src/app/layout.tsx
import "./globals.css";
import type { Metadata } from "next";
import Navbar from "@/components/Navbar";
import { CurriculumAccessGuard } from "@/components/CurriculumAccessGuard";

export const metadata: Metadata = {
  title: "CyberRange Learning Center | Networking, Cybersecurity, Automation, Cloud & AI/ML Academy",
  description: "Structured courses, architectural theory, interactive assessments, and browser-based cloud labs across Enterprise Networking, Cybersecurity, Automation, Cloud Native, and AI & Machine Learning."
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
