"use client";

import * as React from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { ChartTooltipCard } from "@/components/charts/chart-tooltip";
import { formatNumber } from "@/lib/format";
import { claimStatusLabel, CLAIM_STATUSES } from "@/lib/status";

const STATUS_COLOR: Record<string, string> = {
  verified: "var(--savings)",
  partially_supported: "var(--warning)",
  unsupported: "var(--warning)",
  contradicted: "var(--danger)",
  invalid_citation: "var(--danger)",
  inconclusive: "var(--info)",
};

export function ClaimsChart({ counts }: { counts: Record<string, number> }) {
  const data = React.useMemo(
    () =>
      CLAIM_STATUSES.filter((status) => (counts[status] ?? 0) > 0).map((status) => ({
        status,
        label: claimStatusLabel(status),
        count: counts[status] ?? 0,
      })),
    [counts],
  );

  if (data.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center text-[13px] text-muted-foreground">
        No checked claims to chart yet.
      </div>
    );
  }

  // Six possible labels (one reads "Partially supported") crowd a narrow phone-width
  // chart with no gap between ticks at a 0 angle; angling them keeps every label
  // legible without truncating any to the point of ambiguity.
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 4, right: 8, left: 0, bottom: 16 }}>
        <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
        <XAxis
          dataKey="label"
          axisLine={false}
          tickLine={false}
          tick={{ fontSize: 11, fill: "var(--chart-axis)" }}
          interval={0}
          angle={-20}
          textAnchor="end"
          height={40}
        />
        <YAxis allowDecimals={false} axisLine={false} tickLine={false} width={28} tick={{ fontSize: 12, fill: "var(--chart-axis)" }} />
        <Tooltip
          cursor={{ fill: "var(--muted)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.[0]) return null;
            const point = payload[0].payload as { label: string; count: number };
            return (
              <ChartTooltipCard
                title={point.label}
                rows={[{ label: "Claims", value: formatNumber(point.count), color: "var(--chart-evidence)" }]}
              />
            );
          }}
        />
        <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={56}>
          {data.map((d) => (
            <Cell key={d.status} fill={STATUS_COLOR[d.status] ?? "var(--neutral-soft)"} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
