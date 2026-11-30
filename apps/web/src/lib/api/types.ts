/**
 * Named aliases over the generated OpenAPI types (`pnpm gen:api`). Nothing here is
 * hand-written: every shape comes from `schema.d.ts`, which is generated from
 * docs/api/openapi.yaml.
 */
import type { components } from "./schema";

type S = components["schemas"];

export type User = S["UserOut"];
export type Session = S["SessionOut"];
export type Organization = S["OrganizationOut"];
export type OrganizationCreate = S["OrganizationCreate"];
export type Membership = S["MembershipOut"];
export type MemberInvite = S["MemberInvite"];
export type MemberRoleUpdate = S["MemberRoleUpdate"];
export type ApiKey = S["ApiKeyOut"];
export type ApiKeyCreated = S["ApiKeyCreated"];
export type ApiKeyIn = S["ApiKeyIn"];

export type Document = S["DocumentOut"];
export type DocumentCreate = S["DocumentCreate"];
export type DocumentVersion = S["DocumentVersionOut"];
export type DocumentVersionCreate = S["DocumentVersionCreate"];

export type VerificationRun = S["VerificationRunOut"];
export type VerificationRunDetail = S["VerificationRunDetailOut"];
export type VerificationRunCreate = S["VerificationRunCreate"];
export type Citation = S["CitationOut"];
export type Claim = S["ClaimOut"];
export type Evidence = S["EvidenceOut"];
export type JudgeCall = S["JudgeCallOut"];

export type VerificationReport = S["VerificationReportOut"];

export type AuditLogEntry = S["AuditLogOut"];
