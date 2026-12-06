"use client";

import React from "react";

export function DirectorSignature({
  className = "h-12 w-48 text-slate-100",
}: {
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 240 68"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="Signature of Academic Director"
    >
      {/* Sweeping 'A' / 'D' executive monogram */}
      <path
        d="M28 50 C 38 18, 52 10, 56 14 C 60 18, 62 42, 68 48 M32 37 C 46 33, 62 31, 74 34"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Fluid cursive signature stroke with high ascender */}
      <path
        d="M76 43 C 85 34, 92 35, 96 42 C 101 49, 112 20, 118 14 C 121 11, 112 43, 120 45 C 128 47, 136 34, 144 38 C 151 42, 158 45, 168 37 C 178 29, 192 26, 214 28"
        stroke="currentColor"
        strokeWidth="1.85"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Tapered fountain-pen underline */}
      <path
        d="M30 58 C 86 55, 148 54, 212 57"
        stroke="#34d399"
        strokeWidth="1.35"
        strokeLinecap="round"
        opacity="0.85"
      />
    </svg>
  );
}
