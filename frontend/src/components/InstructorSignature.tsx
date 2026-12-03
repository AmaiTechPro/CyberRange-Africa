"use client";

import React, { useMemo } from "react";

function hashSeed(input: string): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export function InstructorSignature({
  name = "Prof. Brian David Amai",
  className = "h-12 w-48 text-slate-100",
  accentColor = "#10B981",
}: {
  name?: string;
  className?: string;
  accentColor?: string;
}) {
  const { primaryPath, flourishPath } = useMemo(() => {
    const clean = (name || "Prof. Brian David Amai").trim();
    const parts = clean.split(/\s+/);
    const seed = hashSeed(clean);

    // Deterministic calligraphic pen stroke tailored to the instructor's name
    let d = "M 16 54 ";
    let x = 16;
    let s = seed;

    parts.forEach((word, wIdx) => {
      // Capital initial flourish
      s = (s * 1664525 + 1013904223) >>> 0;
      const capH = 26 + (s % 12);
      const capW = 14 + ((s >> 4) % 8);
      d += `C ${x - 4} ${54 - capH}, ${x + capW} ${54 - capH - 4}, ${x + capW * 0.65} ${54 - capH * 0.45} `;
      d += `C ${x + 2} ${54 - capH * 0.25}, ${x + capW + 4} ${54 - capH * 0.2}, ${x + capW + 2} 53 `;
      x += capW + 4;

      // Cursive rhythmic letters for the rest of the name token
      const steps = Math.min(Math.max(word.length - 1, 2), 6);
      for (let i = 0; i < steps; i++) {
        s = (s * 1664525 + 1013904223) >>> 0;
        const isAscender = (word.charCodeAt(i + 1) || 97) % 5 === 0;
        const peakY = isAscender ? 24 + (s % 8) : 41 + (s % 7);
        const stepX = 8 + ((s >> 3) % 5);
        if (x + stepX > 232) break;
        d += `C ${x + stepX * 0.35} ${peakY}, ${x + stepX * 0.7} ${peakY - 2}, ${x + stepX} 53 `;
        x += stepX;
      }

      if (wIdx < parts.length - 1 && x < 210) {
        x += 8;
        d += `M ${x} 53 `;
      }
    });

    // Terminal calligraphic sweep
    const endX = Math.min(x + 22, 246);
    const flourish = `M ${Math.max(x - 14, 40)} 58 Q ${(x + endX) / 2} 49 ${endX} 44`;
    return { primaryPath: d, flourishPath: flourish };
  }, [name]);

  return (
    <svg
      viewBox="0 0 260 84"
      className={className}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label={`${name} Official Signature`}
    >
      <path
        d={primaryPath}
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d={flourishPath}
        stroke="currentColor"
        strokeWidth="1.9"
        strokeLinecap="round"
      />
      <path
        d="M 14 70 Q 108 67 210 69"
        stroke={accentColor}
        strokeWidth="2.1"
        strokeLinecap="round"
      />
    </svg>
  );
}
