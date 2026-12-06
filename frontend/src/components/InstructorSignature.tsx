"use client";

import React from "react";

export function InstructorSignature({
  name = "Prof. Brian David Amai",
  className = "h-12 w-48 text-slate-100",
}: {
  name?: string;
  className?: string;
}) {
  // Deterministic subtle slant variation from instructor name while keeping a clean executive stroke
  let h = 2166136261;
  for (let i = 0; i < name.length; i++) {
    h ^= name.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  const tilt = ((h >>> 0) % 7) - 3; // -3 to +3 px subtle calligraphic inflection

  return (
    <svg
      viewBox="0 0 240 68"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label={`Signature of ${name}`}
    >
      {/* Sweeping calligraphic initial */}
      <path
        d={`M22 ${48 + tilt} C 28 16, 48 8, 52 18 C 55 26, 34 31, 29 31 C 44 30, 58 34, 54 44 C 50 53, 30 52, 36 43`}
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Fluid slanted cursive body + ascending terminal flourish */}
      <path
        d={`M56 44 C 66 34, 72 34, 76 42 C 80 48, 90 33, 98 37 C 104 40, 108 46, 118 35 C 128 23, 136 14, 132 28 C 128 42, 134 47, 146 38 C 154 32, 160 36, 168 41 C 178 46, 192 31, 212 22`}
        stroke="currentColor"
        strokeWidth="1.85"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Tapered fountain-pen underline */}
      <path
        d="M24 58 C 78 54, 142 53, 206 56"
        stroke="#34d399"
        strokeWidth="1.35"
        strokeLinecap="round"
        opacity="0.85"
      />
    </svg>
  );
}
