# Constraints (from SPECs)

Source: `/home/spro/development/Heimdall/HeimdallDesign.md` (classified SPEC, confidence: high)

## Current authoritative scope (protocol/nfr — supersedes phased roadmap below)

**"Scope-Entscheidung 2026-07-07" banner (top of doc) — CURRENT, authoritative:**
- Active scope: Android-only MVP = Backend + Eltern-PWA (React) + Flutter child app + **only** the
  Android agent. Core loop: app-groups + time-rules + Quest → TAN → bonus time.
- **Paused** (not deleted, substance retained, not currently active scope):
  - Phase 5 — Windows Agent (security fixes were applied, no further feature development)
  - Phase 7 — iOS Agent (never begun)
  - §7 LLM natural-language rule editor + child chatbot (ongoing API cost, no MVP core value)
  - §9 Advanced Analytics/heatmaps/anomaly detection, Device Coupling, §14 Monetization/Multi-Tenant
- Goal: prove the core loop via dogfooding in the author's own family before reopening further scope.
- Before resuming any paused area: read SECURITY_ANALYSIS.md §4 (known, deliberately open risks per
  area) first.
- type: nfr / scope-boundary
- source: HeimdallDesign.md (banner, lines 7-21)

## Architecture (type: protocol, historical design — still broadly accurate for retained scope)

- 5-component system: FastAPI backend, PostgreSQL + Redis, React PWA (Eltern-Portal), Flutter child
  app UI, native OS agents (Android/Kotlin retained; iOS/Swift and Windows/Python paused per banner
  above).
- Hybrid Flutter + Native decision: shared Flutter UI layer (Quests/TANs/Chat/Status) bridges via
  Method Channels to native agents (Kotlin/Swift) for OS-integration-only capabilities (Accessibility
  Services, FamilyControls) that Flutter cannot reach directly.
- Tech stack: Backend = Python/FastAPI; DB = PostgreSQL + Redis cache; Eltern-Portal = React+TS PWA;
  Mobile UI = Flutter/Dart; Android Agent = Kotlin (native, Accessibility/Device Admin); iOS Agent =
  Swift (native, Phase 7 — paused); Windows Agent = Python + pywin32 (paused); LLM = Claude API
  (Sonnet, vision); Hosting = Hetzner Cloud; CI/CD = GitHub Actions.
- source: HeimdallDesign.md §2 (lines 39-110)

## Data model (type: schema)

- Core entities: Family (1:n) Child (1:n) Device; Child (1:n) AppGroup, Child (1:n) Quest.
- AppGroup: id, name, icon, color, category, apps[], risk_level, child_id.
- TimeRule / DayType: rule scoping by weekday/weekend/holiday/vacation day-type, with inheritance
  (e.g. Feiertag inherits Wochenende + override).
- Device coupling model exists (shared time budget across a child's devices) — **currently paused**
  per scope banner (not in Android-only MVP scope).
- source: HeimdallDesign.md §3 (lines 112-224), §4.2 (lines 242-263)

## Rule engine priority cascade (type: protocol)

Evaluation order, highest to lowest priority: active TANs > exception rules (e.g. birthday) >
day-type-specific rules > weekday/weekend rules > base/default rules.
- source: HeimdallDesign.md §4.1 (lines 226-240)

## TAN system / Quest system (type: protocol)

- TAN types: time / group_unlock / extend_window / override; human-readable themed codes.
- Quest lifecycle: proof types include photo, checklist (`proof_type='checklist'` already in enum);
  AI-verify via Claude vision as optional confidence-scored pre-check, hard approval reserved for
  parent (per SECURITY_ANALYSIS.md S3 fix — this is a security-driven constraint that narrows the
  original design's more permissive auto-approve flow described here).
- source: HeimdallDesign.md §5-6 (lines 305-497)

## Security & DSGVO baseline (type: nfr) — NOTE: superseded in part, see Conflicts report

- Original design baseline: TLS 1.3, AES-256 encryption at rest (blanket claim), JWT + refresh
  tokens, RBAC (Parent/Child/Admin), usage-data retention "12 months", no content-based profiling,
  anonymized LLM prompts ("Kind A" not real name), German/Hetzner hosting.
- **Auto-resolved against SECURITY_ANALYSIS.md (ADR, higher precedence, describes actual
  implemented state):** usage-data retention is actually 90 days (auto-cleanup job), not 12 months;
  encryption-at-rest is NOT blanket — quest proof photos have no at-rest encryption (family-scoped
  access control only). See CONFLICTS report, INFO bucket.
- source: HeimdallDesign.md §11.1 (lines 1026-1054)

## Anti-circumvention baseline (type: nfr) — NOTE: superseded in part, see Conflicts report

- Original design claims: Android — device-admin uninstall protection, accessibility-service
  auto-restart, safe-mode detection, secondary-profile detection; Windows — "protected service,
  standard user cannot stop it", registry protection, hosts-file monitoring, proxy/VPN detection;
  general — 60s heartbeat, tamper-detection → "automatic device lock".
- **Auto-resolved against SECURITY_ANALYSIS.md (ADR, higher precedence, describes actual accepted
  state):** Windows service is NOT actually unstoppable by a standard user — child can kill it via
  Task Manager/tray; the heartbeat watchdog only alerts parents after the fact, it does not prevent
  or auto-lock. Tamper detection is SharedPrefs-flag-based and root-fakeable, not enforced. Safe Mode
  is detected only, not prevented. See CONFLICTS report, INFO bucket.
- source: HeimdallDesign.md §11.2 (lines 1056-1082)

## Phased roadmap (type: nfr/historical — superseded by Scope-Entscheidung banner for anything not
in Android-only MVP; retained here for provenance only)

Phase 1 Foundation → Phase 2 Quest-System + Flutter UI → Phase 3 LLM-Integration → Phase 4 Android
Agent (Kotlin) → Phase 5 Windows Agent (**paused**) → Phase 6 Analytics & Polish → Phase 7 iOS Agent
(**paused**, never begun). Original full-vision estimate ~26-36 weeks; PROJEKT-ANALYSE-2026-07-06.md
independently estimated ~18-30 person-months for the full vision and recommended the scope cut that
the banner above reflects.
- source: HeimdallDesign.md §12 (lines 1086-1268)

## API design / DB schema (type: api-contract / schema)

- REST/WebSocket API surface and full Alembic-migrated PostgreSQL schema are detailed in §13
  (lines 1271-1507) of the source doc — treat as living reference for the retained
  Backend+PWA+Flutter+Android scope; not reproduced verbatim here, consult source directly for
  implementation.
- source: HeimdallDesign.md §13 (lines 1269-1507)

## Monetization (type: nfr — paused per scope banner)

- Freemium model sketched (Free / Family €4.99 / Family Plus €7.99) with cost calc ~€7-9/family/month.
- PROJEKT-ANALYSE-2026-07-06.md independently flagged this model as not economically validated
  (Family tier likely loss-making at stated costs, no CAC/churn/tax/AGB accounted for) — see
  context.md. Both sources agree monetization is optional/deferred, not committed scope.
- source: HeimdallDesign.md §14 (lines 1508-1540)
