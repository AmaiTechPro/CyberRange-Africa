"use client";

import React from "react";

export function AcademyLogo({ size = 34 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="shrink-0"
      aria-label="CyberRange Learning Center Emblem"
    >
      <defs>
        <linearGradient id="craShieldGrad" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#10B981" />
          <stop offset="100%" stopColor="#059669" />
        </linearGradient>
        <linearGradient id="craGoldGrad" x1="16" y1="12" x2="48" y2="52" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#FBBF24" />
          <stop offset="100%" stopColor="#D97706" />
        </linearGradient>
      </defs>
      <path
        d="M32 4L54 13V30C54 44.5 44.5 55.8 32 60C19.5 55.8 10 44.5 10 30V13L32 4Z"
        fill="#020617"
        stroke="url(#craShieldGrad)"
        strokeWidth="3.5"
      />
      <circle cx="32" cy="31" r="14" stroke="url(#craGoldGrad)" strokeWidth="1.75" strokeDasharray="3 2" />
      <line x1="32" y1="21" x2="23" y2="36" stroke="#34D399" strokeWidth="2.2" />
      <line x1="32" y1="21" x2="41" y2="36" stroke="#34D399" strokeWidth="2.2" />
      <line x1="23" y1="36" x2="41" y2="36" stroke="#34D399" strokeWidth="2.2" />
      <circle cx="32" cy="21" r="3.5" fill="#FBBF24" />
      <circle cx="23" cy="36" r="3.2" fill="#10B981" />
      <circle cx="41" cy="36" r="3.2" fill="#10B981" />
    </svg>
  );
}
