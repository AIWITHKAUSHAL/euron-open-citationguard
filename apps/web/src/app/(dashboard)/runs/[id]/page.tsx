"use client";

import { useParams } from "next/navigation";

import { RunDetailScreen } from "@/features/runs/components/run-detail-screen";
import { useActiveOrg } from "@/features/orgs/api";

export default function RunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { org } = useActiveOrg();
  if (!org) return null;
  return <RunDetailScreen orgId={org.id} runId={id} />;
}
