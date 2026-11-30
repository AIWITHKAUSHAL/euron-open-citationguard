"use client";

import { useParams } from "next/navigation";

import { DocumentDetailScreen } from "@/features/documents/components/document-detail-screen";
import { useActiveOrg } from "@/features/orgs/api";

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { org } = useActiveOrg();
  if (!org) return null;
  return <DocumentDetailScreen orgId={org.id} documentId={id} />;
}
