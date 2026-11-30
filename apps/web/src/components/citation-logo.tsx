"use client";

import { useId } from "react";

import { cn } from "@/lib/cn";

/** The CitationGuard mark: a verification check inside an open quotation mark, the
 * product's whole idea in one glyph: a citation is checked, not just quoted. */
export function CitationMark({ className }: { className?: string }) {
  // A unique gradient id per instance: when the first SVG defining a shared id sits in a
  // hidden subtree (the collapsed sidebar on phones), browsers resolve the fill to nothing.
  const gradient = `cg-mark-${useId().replace(/:/g, "")}`;
  return (
    <svg viewBox="0 0 32 32" aria-hidden className={cn("size-7 shrink-0", className)}>
      <defs>
        <linearGradient id={gradient} x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="var(--chart-evidence)" />
          <stop offset="1" stopColor="var(--primary)" />
        </linearGradient>
      </defs>
      <rect x="3" y="3" width="26" height="26" rx="8" fill={`url(#${gradient})`} />
      {/* Two quotation-mark blocks: the citation being checked. */}
      <rect x="9" y="10" width="4.6" height="4.6" rx="1" fill="white" fillOpacity="0.85" />
      <rect x="16.4" y="10" width="4.6" height="4.6" rx="1" fill="white" fillOpacity="0.85" />
      {/* A verification check, overlapping both blocks: the citation was checked, not
          just quoted. */}
      <path
        d="M9.6 19.6l3.1 3.2 7.7-8"
        fill="none"
        stroke="white"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function CitationLogo({ className, collapsed = false }: { className?: string; collapsed?: boolean }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <CitationMark />
      {!collapsed && (
        <span className="text-[15px] font-semibold tracking-[-0.02em] text-foreground">CitationGuard</span>
      )}
    </span>
  );
}
