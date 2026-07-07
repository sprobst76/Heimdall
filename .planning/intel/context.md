# Context (from DOCs)

## Topic: Original security/architecture audit (superseded — historical)

Source: `/home/spro/development/Heimdall/PROJEKT-ANALYSE-2026-07-06.md` (DOC, classified high
confidence). This is the read-only full-project analysis that triggered the 2026-07-06/07
remediation session. **Superseded wherever it overlaps with SECURITY_ANALYSIS.md (ADR)** — treat
the findings below as historical trigger material, not as open TODOs; check decisions.md first.

- Scope-cut recommendation (adopted): "Radikaler Scope-Schnitt auf Android-only-MVP; erst 5
  CRITICAL-Findings schließen, dann dogfooden." This recommendation is the direct origin of the
  Scope-Entscheidung banner now in HeimdallDesign.md and is now current authoritative scope (see
  constraints.md).
- Findings at time of audit: 5 CRITICAL, 9 HIGH, 10 MEDIUM, 7 LOW (31 total). The 5 CRITICAL (S1
  cross-family IDOR, S2 TOTP plaintext, A1 Android agent unwired, W1 Windows control-server
  unauthenticated on LAN, W2 Windows device-token plaintext) plus several HIGH/MEDIUM/LOW items are
  recorded in SECURITY_ANALYSIS.md §3 as fixed — see decisions.md for the authoritative current
  status of each.
- Completion assessment per component at audit time: Backend ~95%, Eltern-Portal ~85-90%, Flutter UI
  ~85% (but defaults to `MockApiService`), Android agent ~80% code / ~25% hardening (~55-60%
  weighted — driven up significantly since by the A1 fix), Windows agent ~65-70%, iOS 0% (not
  begun, deliberately deprioritized).
- Business-case take: market saturated by free incumbents (Google Family Link, Apple Screen Time)
  and paid competitors (Qustodio/Bark/mSpy ~€10-15/mo); the "earn time via quests" loop is a genuine
  differentiator but a niche-within-a-niche, copyable once proven. Monetization model as sketched in
  HeimdallDesign.md §14 assessed as not fully solvent (Family tier at €4.99 likely deficitary against
  ~€7-9/family/month cost once payment fees/store cut/CAC/churn/support/legal are included). Overall
  recommendation: dogfood-first, no commercialization push; scope-cut MVP rather than full shutdown.
- Its own internal critique of the *previous* version of SECURITY_ANALYSIS.md (proposed client-side
  family-key encryption, ZKP for photo verification, missed IDOR/TOTP-plaintext/self-approval) has
  since been addressed by the SECURITY_ANALYSIS.md rewrite now in the ADR set (which explicitly
  drops the ZKP idea, and covers IDOR/TOTP/self-approval under S1/S2/A2-W3/S3). No longer a live gap.
- source: PROJEKT-ANALYSE-2026-07-06.md (full doc)

## Topic: Feature backlog for 4 features — all already implemented (superseded — historical)

Source: `/home/spro/development/Heimdall/docs/local/FEATURE-PLAN.md` (DOC, local/non-pushed,
classified high confidence). Header dated 2026-07-07 states all 4 features below are already
implemented; this doc is retained for historical/provenance context only, not as open backlog.

1. **Ferienmodus (vacation mode)** — `DayTypeOverride` model, OpenHolidays API (DE-BW) sync endpoint,
   `TimeRule.day_types` array, `rule_engine.get_today_day_type()`. Now implemented via
   `HolidaysPage.tsx`.
2. **Belohnung bei wenig Nutzung (low-usage reward)** — proposed `UsageRewardRule` model
   (trigger_type: daily_under/streak_under/group_free, threshold_minutes, reward_minutes) and
   `usage_reward_service.evaluate_daily_rewards()` daily scheduler job. Now implemented via
   `usage_reward_service.py`.
3. **Familien-Registrierung (family registration frontend)** — backend `POST /auth/register` already
   existed; frontend registration page + optional `FamilyInvitation` model/endpoints proposed. Now
   implemented via registration tab in `LoginPage.tsx`.
4. **Quest-Kategorien / Schulaufgaben (quest categories/homework)** — predefined categories+icons,
   new `QuestTemplate` fields (subject, estimated_minutes, difficulty), AI-verify for homework
   photos, checklist-quest UI (`proof_type='checklist'` already existed in enum). Now implemented via
   category/homework fields in `QuestsPage.tsx`.
- source: docs/local/FEATURE-PLAN.md (full doc)

## Topic: Deployment infrastructure (current reference)

Source: `/home/spro/development/Heimdall/docs/local/DEPLOYMENT.md` (DOC, local/non-pushed).

- VPS via SSH alias `halbewahrheit21-cloud`; domain `heimdall.lab.halbewahrheit21.de`; install path
  `/srv/heimdall`; Traefik reverse proxy (shared `ai-lab_ai-lab` network, also serves
  VibedInsight/VibedTracker); Cloudflare certresolver for TLS.
- Containers: `heimdall-api` (Python 3.12-slim, 256M), `heimdall-web` (nginx:alpine, 64M),
  `heimdall-postgres` (postgres:16-alpine, 256M), `heimdall-redis` (redis:7-alpine, 64M), each with
  healthchecks.
- Traefik routing priorities: `heimdall-api` (Host+PathPrefix `/api`,`/health`,`/docs`,`/openapi.json`,
  priority 20) beats `heimdall-web` (catch-all, priority 10).
- Deployment via `deploy.sh` (install/update/status/logs/backup/migrate/restart/stop).
- Known open issue (cosmetic): PWA manifest references `icon-192.png`/`icon-512.png` that don't
  exist, causing a console warning.
- Test/fake data: admin login, "Familie Probst" (children Max 12, Lena 9) with device tokens and app
  groups, 41 synthetic usage events over 7 days — this is test data, not production seed data.
- source: docs/local/DEPLOYMENT.md (full doc)

## Topic: Deployment chronology / history log (current reference)

Source: `/home/spro/development/Heimdall/docs/local/DEPLOYMENT-CHRONOLOGIE.md` (DOC, local/non-pushed).

Phased log of the production rollout, each with root cause + fix, useful as institutional memory for
future infra work:
1. Backend deploy (commit d808949): Dockerfile (Python 3.12-slim + uv), docker-compose (API+PG+Redis,
   Traefik labels), `deploy.sh`.
2. Frontend deploy (commit 25dfeae): multi-stage Docker build (node:22-alpine → nginx:alpine), SPA
   nginx config, Traefik router split (api priority 20 / web priority 10).
3. TypeScript build fixes (commit 12a6b32): 9 compile errors (React 19 `useRef` typing, various
   component/type issues).
4. Web healthcheck fix (commit 4a03728): `wget` fails in nginx:alpine → switched to `curl -sf`.
5. `FAMILY_ID='demo'` hardcode removed (commit b4f2837): 7 frontend files hardcoded a demo family id
   → replaced with `useFamilyId()` hook backed by `/auth/me`.
6. Query guards (commit e107a87): hooks fired before `familyId` resolved → added `enabled: !!familyId`
   guards.
7. Mixed-content/307-redirect fix (commits f404fe4 + 2973a2a): FastAPI's trailing-slash redirects used
   `http://` behind Traefik's TLS termination; fixed via `x-forwarded-proto` scheme-rewrite middleware
   (matches the middleware documented in DEPLOYMENT.md's "known issues" section — consistent, not a
   conflict).
8. Fake test data seeded via direct SQL (admin user, Familie Probst, devices, app groups, 41 usage
   events) — matches DEPLOYMENT.md's description, consistent.
9. Analytics 500 fix (commit 629d2c4): SQLAlchemy `func.date_trunc("week", col)` rendered as a bound
   parameter, causing a PostgreSQL `GroupingError` in GROUP BY/ORDER BY; fixed via
   `literal_column("'week'")`. This is the same fix independently referenced in DEPLOYMENT.md's
   "known issues" section — consistent, not a conflict.
- source: docs/local/DEPLOYMENT-CHRONOLOGIE.md (full doc)
