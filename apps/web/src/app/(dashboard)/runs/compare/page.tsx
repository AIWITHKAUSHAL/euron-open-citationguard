"use client";

import { GitCompareIcon } from "lucide-react";
import { useSearchParams } from "next/navigation";

import { EmptyState } from "@/components/empty-state";
import { RunComparisonScreen } from "@/features/runs/components/run-comparison-screen";
import { useActiveOrg } from "@/features/orgs/api";

export default function RunComparePage() {
  const params = useSearchParams();
  const { org } = useActiveOrg();
  const a = params.get("a");
  const b = params.get("b");

  if (!a || !b) {
    return (
      <EmptyState
        icon={GitCompareIcon}
        title="Select two runs to compare"
        description="Go to Verification runs, select two runs with the checkboxes, then choose Compare selected."
      />
    );
  }
  if (!org) return null;
  return <RunComparisonScreen orgId={org.id} runIdA={a} runIdB={b} />;
}
