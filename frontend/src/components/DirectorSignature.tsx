"use client";

import React from "react";

export function DirectorSignature({
  className = "h-12 w-48 text-slate-100",
  accentColor = "#10B981",
}: {
  className?: string;
  accentColor?: string;
}) {
  return (
    <svg
      viewBox="0 0 260 88"
      className={className}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="Brian David Amai Official Signature"
    >
      {/* Capital B vertical stem & double loops */}
      <path
        d="M 28 14 L 28 66 M 24 16 C 48 11, 68 23, 52 36 C 42 43, 28 41, 28 41 C 52 38, 74 49, 54 63 C 42 70, 26 66, 28 62"
        stroke="currentColor"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Flowing cursive body ("rian"), tall 'd' loop, and trailing terminal sweep */}
      <path
        d="M 54 56 C 62 43, 68 58, 74 55 C 80 52, 84 44, 88 55 C 92 61, 98 45, 103 55 C 108 61, 114 45, 120 55 C 125 60, 134 55, 146 42 C 156 30, 156 12, 150 13 C 144 14, 144 45, 151 57 C 156 64, 168 58, 178 48 C 185 41, 189 55, 196 54 C 204 53, 214 44, 224 41 C 232 39, 238 45, 244 43"
        stroke="currentColor"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Signature underline bar */}
      <path
        d="M 20 75 Q 112 72 198 74"
        stroke={accentColor}
        strokeWidth="2.2"
        strokeLinecap="round"
      />
    </svg>
  );
}
