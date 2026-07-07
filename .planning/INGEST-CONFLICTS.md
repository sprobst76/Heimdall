## Conflict Detection Report

### BLOCKERS (0)

None found.

- No two LOCKED ADRs contradict. Only one ADR was ingested (SECURITY_ANALYSIS.md); its §4
  deferred-risk items are treated as locked per ingest instructions but do not contradict each
  other or any other locked decision.
- MODE=new: no existing `.planning/` locked decisions to check ingest content against.
- No classification carried `UNKNOWN` type or `low` confidence (SECURITY_ANALYSIS.md is `medium`
  confidence due to a structural mismatch — audit-report shape vs classic ADR shape — but the type
  itself is manifest-asserted and unambiguous, not `UNKNOWN`).

### WARNINGS (0)

None found.

- No PRD documents were ingested, so no competing-acceptance-criteria variants exist to surface.
  If PRDs are added in a future ingest that overlap this scope, re-run to populate this bucket.

### INFO (6)

[INFO] Mutual cross-reference between PROJEKT-ANALYSE-2026-07-06.md and SECURITY_ANALYSIS.md
  Note: PROJEKT-ANALYSE-2026-07-06.md (DOC) cross_refs SECURITY_ANALYSIS.md, and SECURITY_ANALYSIS.md
  (ADR) cross_refs PROJEKT-ANALYSE-2026-07-06.md — a 2-node mutual citation, technically a cycle in
  the ref graph. Assessed as non-blocking: this is a citation relationship (audit → rewrite that
  addresses it), not a circular precedence dependency. Ingest instructions explicitly state
  SECURITY_ANALYSIS.md supersedes PROJEKT-ANALYSE-2026-07-06.md wherever they overlap (ADR > DOC by
  default precedence too), so ordering is unambiguous. Synthesis proceeded on both docs.

[INFO] Auto-resolved: ADR supersedes original security findings in PROJEKT-ANALYSE-2026-07-06.md
  Note: 12 findings from PROJEKT-ANALYSE-2026-07-06.md (S1, S2, A1, W1, W2, S3, S4, S5, S6, S7, S8,
  S9) are recorded as fixed in SECURITY_ANALYSIS.md §3. Per ADR > DOC precedence and explicit ingest
  instructions, SECURITY_ANALYSIS.md's current-state account wins; PROJEKT-ANALYSE-2026-07-06.md is
  retained in context.md as historical trigger material only, not as open scope/TODOs.
  source: PROJEKT-ANALYSE-2026-07-06.md, SECURITY_ANALYSIS.md §3

[INFO] Auto-resolved: ADR overrides SPEC on data-retention period
  Found: HeimdallDesign.md §11.1 states usage-data deletion concept "nach 12 Monaten" (12 months).
  Note: SECURITY_ANALYSIS.md's data-classification table documents the actual implemented cleanup
  job deletes usage data after 90 days. ADR > SPEC by default precedence; SECURITY_ANALYSIS.md
  reflects the real current code state. Synthesized intel (constraints.md) records 90 days as
  current; the 12-month figure is flagged there as superseded original-design intent.
  source: HeimdallDesign.md §11.1, SECURITY_ANALYSIS.md §2

[INFO] Auto-resolved: ADR overrides SPEC on encryption-at-rest scope
  Found: HeimdallDesign.md §11.1 makes a blanket claim "Verschlüsselung at Rest (AES-256)" covering
  data at rest generally.
  Note: SECURITY_ANALYSIS.md's data-classification table shows per-datatype reality: TOTP secret is
  AES-256-GCM encrypted, device tokens are DPAPI/SHA-256-hashed, but quest proof photos have
  explicitly NO at-rest encryption (family-scoped access control only). ADR > SPEC; synthesized
  intel records the per-datatype reality, not the blanket claim.
  source: HeimdallDesign.md §11.1, SECURITY_ANALYSIS.md §2

[INFO] Auto-resolved: ADR overrides SPEC on Windows agent tamper resistance
  Found: HeimdallDesign.md §11.2 (Anti_Circumvention) claims the Windows agent is a "Protected
  Service: Standard-User kann nicht stoppen" (standard user cannot stop it) and that general
  tamper-detection triggers "Automatische Geräte-Sperre" (automatic device lock).
  Note: SECURITY_ANALYSIS.md §4 records as a locked, deliberately-accepted risk that a child CAN
  kill the Windows agent via Task Manager/tray, and the heartbeat watchdog only alerts parents
  *after the fact* — it does not prevent termination or auto-lock the device. Tamper-detection is a
  root-fakeable SharedPrefs flag on Android, and Safe Mode is detected but not prevented. ADR > SPEC;
  synthesized intel (constraints.md) records the ADR's actual/accepted-risk version as current.
  source: HeimdallDesign.md §11.2, SECURITY_ANALYSIS.md §4

[INFO] Intra-document supersession: Scope-Entscheidung banner overrides HeimdallDesign.md's own
  Phase 5-7 roadmap and §9/§14 sections
  Note: HeimdallDesign.md carries a "Scope-Entscheidung (2026-07-07)" banner at the top explicitly
  pausing Phase 5 (Windows Agent), Phase 7 (iOS Agent), §7 (LLM text editor/chatbot), §9 (Advanced
  Analytics, Device Coupling), and §14 (Monetization/Multi-Tenant) — all still described as active
  scope further down in the same document's §4.2, §7, §9, §12, §14. Per ingest instructions the
  banner is authoritative current scope; the rest of the phased content is retained in constraints.md
  as historical/superseded design record, not as open scope.
  source: HeimdallDesign.md (banner, lines 7-21; §4.2, §7, §9, §12, §14)

---

GSD > No blockers detected — synthesis proceeded on all 6 documents. No warnings — nothing awaiting
user resolution. Safe to route to `gsd-roadmapper`.
