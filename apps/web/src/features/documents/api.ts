"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, unwrap } from "@/lib/api/client";
import type { DocumentCreate, DocumentVersionCreate } from "@/lib/api/types";
import { qk, STALE } from "@/lib/query-keys";

export function useDocuments(orgId: string) {
  return useQuery({
    queryKey: qk.documents(orgId),
    queryFn: () => unwrap(api.GET("/api/v1/orgs/{org_id}/documents", { params: { path: { org_id: orgId } } })),
    enabled: !!orgId,
    staleTime: STALE.list,
  });
}

export function useDocument(orgId: string, documentId: string | undefined) {
  return useQuery({
    queryKey: qk.document(orgId, documentId ?? ""),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/orgs/{org_id}/documents/{document_id}", {
          params: { path: { org_id: orgId, document_id: documentId ?? "" } },
        }),
      ),
    enabled: !!orgId && !!documentId,
    staleTime: STALE.list,
  });
}

export function useDocumentVersions(orgId: string, documentId: string | undefined) {
  return useQuery({
    queryKey: qk.documentVersions(orgId, documentId ?? ""),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/orgs/{org_id}/documents/{document_id}/versions", {
          params: { path: { org_id: orgId, document_id: documentId ?? "" } },
        }),
      ),
    enabled: !!orgId && !!documentId,
    staleTime: STALE.list,
  });
}

export function useUploadDocument(orgId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: DocumentCreate) =>
      unwrap(api.POST("/api/v1/orgs/{org_id}/documents", { params: { path: { org_id: orgId } }, body })),
    onSuccess: () => client.invalidateQueries({ queryKey: qk.documents(orgId) }),
  });
}

export function useUploadNewVersion(orgId: string, documentId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: DocumentVersionCreate) =>
      unwrap(
        api.POST("/api/v1/orgs/{org_id}/documents/{document_id}/versions", {
          params: { path: { org_id: orgId, document_id: documentId } },
          body,
        }),
      ),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: qk.document(orgId, documentId) });
      void client.invalidateQueries({ queryKey: qk.documentVersions(orgId, documentId) });
      void client.invalidateQueries({ queryKey: qk.documents(orgId) });
    },
  });
}
