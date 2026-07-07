# Ingest Synthesis Summary — Heimdall

Mode: `new` (no prior `.planning/` context to merge against)
Classifications consumed: 6/6 from `.planning/intel/classifications/`

## Doc counts by type

- SPEC: 1 — HeimdallDesign.md
- ADR: 1 — SECURITY_ANALYSIS.md
- DOC: 4 — PROJEKT-ANALYSE-2026-07-06.md, docs/local/FEATURE-PLAN.md, docs/local/DEPLOYMENT.md,
  docs/local/DEPLOYMENT-CHRONOLOGIE.md
- PRD: 0

## Decisions (decisions.md)

- 1 foundational locked structural principle (D0: agent-on-adversarial-hardware limit)
- 16 implemented-fix decisions (S1-S9, A1, W1, W2, plus 4 unlabeled) recording current security
  posture, all sourced from SECURITY_ANALYSIS.md §3
- 5 locked/deliberately-deferred-risk decision groups (A2/W3 TOTP-on-device, offline-cache
  signing, Windows exe-name bypass, a bundle of 7 accepted device-side limitations, Play Store
  policy risk), all sourced from SECURITY_ANALYSIS.md §4 — treated as locked per explicit ingest
  instructions overriding the classifier's `locked:false`/confidence:medium flag

## Requirements (requirements.md)

- 0 — no PRD documents in this ingest batch. `docs/local/FEATURE-PLAN.md` structurally resembles a
  PRD but is classified DOC and its own header marks all 4 described features as already
  implemented; treated as historical context only, not extracted as requirements.

## Constraints (constraints.md)

- 1 current authoritative scope-boundary constraint (Scope-Entscheidung 2026-07-07 banner:
  Android-only MVP)
- Architecture, data model, rule-engine cascade, TAN/Quest system, API/DB-schema pointer: extracted
  as-is from HeimdallDesign.md, still broadly applicable to retained scope
- Security/DSGVO baseline and anti-circumvention baseline: extracted with explicit supersession
  notes where SECURITY_ANALYSIS.md (ADR) overrides specific claims (data retention 90d not 12mo;
  per-datatype encryption reality not blanket AES-256; Windows agent is not actually unstoppable,
  tamper-detection is not auto-enforcing)
- Phased roadmap (Phase 1-7) and Monetization (§14): retained for provenance, marked historical/
  paused per the scope banner

## Context (context.md)

- 4 topics: original security/architecture audit (superseded, historical), 4-feature backlog (all
  already implemented, historical), deployment infrastructure (current reference), deployment
  chronology (current reference/history log)

## Conflicts

- 0 BLOCKERS
- 0 WARNINGS (competing variants)
- 6 INFO (auto-resolved / transparency notes — see below)

Full detail: `/home/spro/development/Heimdall/.planning/INGEST-CONFLICTS.md`

Key auto-resolutions (all ADR/precedence wins over SPEC or DOC, per default precedence
`ADR > SPEC > PRD > DOC`, no manifest overrides changed this ordering):
1. Mutual PROJEKT-ANALYSE ↔ SECURITY_ANALYSIS cross-reference — assessed non-blocking (citation, not
   circular precedence); SECURITY_ANALYSIS wins per explicit supersession instruction.
2. SECURITY_ANALYSIS supersedes 12 findings in PROJEKT-ANALYSE (now fixed).
3. SECURITY_ANALYSIS overrides HeimdallDesign.md's "12 months" data-retention claim (actual: 90 days).
4. SECURITY_ANALYSIS overrides HeimdallDesign.md's blanket "AES-256 at rest" claim (actual: per
   data-type, quest photos unencrypted at rest).
5. SECURITY_ANALYSIS overrides HeimdallDesign.md's "Windows service unstoppable / auto-lock on
   tamper" claim (actual: child can kill it, watchdog only alerts after the fact).
6. HeimdallDesign.md's own Scope-Entscheidung banner overrides its own later Phase 5-7/§9/§14 content
   (intra-document supersession).

## Entry points for downstream consumers

- `decisions.md` — locked + implemented security decisions
- `requirements.md` — empty (no PRDs ingested)
- `constraints.md` — architecture/spec constraints with current-scope banner as the top-line
  authoritative boundary
- `context.md` — historical audit trail + current deployment reference
- `INGEST-CONFLICTS.md` — full conflict detail (0 blockers, 0 warnings, 6 info)

STATUS: READY — safe to route to `gsd-roadmapper`.
