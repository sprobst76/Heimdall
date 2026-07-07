# Heimdall

## What This Is

Heimdall is a parental screen-time system where a child earns bonus device time by completing
real-world Quests, verified via TAN codes and optional AI-assisted (Claude vision) photo review,
enforced through an Android accessibility-service agent, a Flutter child app, and a React parent
portal ("Eltern-PWA"). Originally designed as a multi-platform (Android + iOS + Windows) product
with LLM chat and analytics ambitions, it is now deliberately scope-cut to an **Android-only MVP**
for personal family dogfooding (Scope-Entscheidung 2026-07-07).

## Core Value

The quest-loop (app-groups + time-rules + Quest → TAN → bonus time) runs stably in Stefan's own
family's daily life — the child actually uses it, and no critical security incident occurs. There
is no commercialization goal; success is dogfooding stability, not market traction.

## Requirements

### Validated

<!-- Shipped and confirmed via test suites (backend 230 tests, windows-agent 49 tests, mobile 30
tests — all passing) and/or live production deployment. -->

- ✓ Core loop: app-groups + time-rules + Quest → TAN → bonus time (Backend + Flutter + Android agent)
- ✓ Rule engine priority cascade: active TANs > exception rules > day-type rules > weekday/weekend > base rules
- ✓ Vacation/holiday day-type sync (OpenHolidays API, DE-BW) via `HolidaysPage.tsx`
- ✓ Low-usage reward system (`usage_reward_service.py`, daily scheduler)
- ✓ Family registration frontend (registration tab in `LoginPage.tsx`)
- ✓ Quest categories / homework fields + checklist proof type + AI-assisted (Claude vision)
  pre-check with parent-only hard approval (`QuestsPage.tsx`)
- ✓ S1 — Cross-family IDOR closed on all analytics endpoints
- ✓ S2 — TOTP secret encrypted at rest (AES-256-GCM, separate key, migrated)
- ✓ A1 — Android agent wired to real device token (self-registration + Flutter `AuthProvider` fix)
- ✓ W1 — Windows remote-control server bound to localhost + shared secret, demo-mode only
- ✓ W2 — Windows device token encrypted via DPAPI (machine-scope)
- ✓ S3 — `/llm/verify-proof` parent-only; auto-approve never attributed to the child
- ✓ S4 — TAN codes generated with `secrets` (not `random`)
- ✓ S5 — Rate-limit key trusts `X-Forwarded-For` only from configured proxies
- ✓ S6 — PIN format enforced (4–8 digits)
- ✓ S7 — Upload delivery scoped by family + access check
- ✓ S8 — Device/portal tokens moved out of WS plaintext into handshake auth
- ✓ S9 — TAN redeem endpoint rate-limited (10/min)
- ✓ Web frontend moved to httpOnly cookies + CSRF (double-submit); Bearer clients unchanged
- ✓ Heartbeat watchdog (alerts on >10 min silent device)
- ✓ Android release builds forbid cleartext HTTP (`networkSecurityConfig`)
- ✓ CI: pytest + `pip-audit`, Dependabot on all 4 ecosystems
- ✓ Production deployment live: VPS (`heimdall.lab.halbewahrheit21.de`) via Docker Compose + Traefik
  (api/web/postgres/redis containers, healthchecks, `deploy.sh` lifecycle)

### Active

<!-- Current roadmap scope — see ROADMAP.md Phases 1-3. -->

- [ ] REL-01: PWA manifest icon files exist and resolve (no console warning)
- [ ] REL-02: Android distribution path (sideload vs Play Store) decided and documented
- [ ] REL-03: Fresh end-to-end install verified against production VPS
- [ ] DOG-01: Child device enrolled against production backend, enforcing real time-rules
- [ ] DOG-02: Full quest-loop completed in a real (non-test) family session
- [ ] DOG-03: No critical security incident during initial multi-week dogfooding window
- [ ] STAB-01: Real-world bugs/friction logged with explicit fix/defer decision
- [ ] STAB-02: Any fix touching a locked accepted-risk area escalated to Stefan, not silently patched
- [ ] STAB-03: Stefan can state whether the core loop is stable enough for continued daily use

### Out of Scope

<!-- Explicit boundaries, per Scope-Entscheidung 2026-07-07 and SECURITY_ANALYSIS.md §4. -->

- Windows Agent further feature development — paused; security fixes (W1, W2) applied, no further
  investment until Android-only dogfooding proves the core loop
- iOS Agent (Phase 7) — paused, never begun; no MVP core value until Android proves out
- LLM natural-language rule editor + child chatbot (§7) — paused; ongoing API cost, not core value
- Advanced Analytics/heatmaps/anomaly detection, Device Coupling, Monetization/Multi-Tenant (§9, §14)
  — paused; no commercialization goal for this milestone
- A2/W3 — TOTP secret reaching child device in plaintext — **locked accepted risk**; real fix needs
  a server-side challenge/response redesign, not an encryption patch. Do not re-open without a
  fresh human decision.
- Offline rule cache: no HMAC signature, no encryption — **locked accepted risk**; a signature
  without first fixing A2/W3 would be security theater. `EncryptedSharedPreferences` independently
  worthwhile but unverified.
- Windows app-blocking bypassable via `.exe` rename — **locked accepted risk**; low security gain
  vs. rework cost, and moot while Windows Agent is paused.
- 7 accepted device-side limitations (tamper-flag root-fakeable, Safe Mode outage, A11y/Device-Admin
  disable, clock manipulation, overlay bypass via `FLAG_NOT_TOUCH_MODAL`, VPN detect-only,
  Windows kill-via-Task-Manager) — **locked**, root cause is D0 (below), only closable via
  Device-Owner/MDM provisioning
- Play Store policy risk (AccessibilityService + FOREGROUND_SERVICE_SPECIAL_USE regulation) —
  **locked**, requires store dialogue not a code fix; resolved by distribution decision (REL-02)

## Context

- Substantially-built system (~336 files, ~30k LOC), not greenfield. Went through a major
  security-remediation pass (2026-07-06/07) after `PROJEKT-ANALYSE-2026-07-06.md` found 5 CRITICAL
  / 9 HIGH / 10 MEDIUM / 7 LOW findings; all 5 CRITICAL + most HIGH/MEDIUM fixed, recorded in
  `SECURITY_ANALYSIS.md`.
- Business-case context (historical, not a driver of current scope): market saturated by free
  (Google Family Link, Apple Screen Time) and paid incumbents (Qustodio/Bark/mSpy); "earn time via
  quests" is a genuine differentiator but niche and copyable. Sketched freemium model
  (Free/€4.99/€7.99) assessed as likely not solvent once CAC/churn/support/legal are included.
  Recommendation adopted: dogfood-first, no commercialization push.
- Deployment reference: VPS via SSH alias `halbewahrheit21-cloud`, domain
  `heimdall.lab.halbewahrheit21.de`, install path `/srv/heimdall`, Traefik shared network
  (`ai-lab_ai-lab`), Cloudflare certresolver. Containers: `heimdall-api` (Python 3.12-slim),
  `heimdall-web` (nginx:alpine), `heimdall-postgres` (postgres:16-alpine),
  `heimdall-redis` (redis:7-alpine).
- Known open cosmetic issue: PWA manifest references `icon-192.png`/`icon-512.png` that don't
  exist (console warning only, not blocking).
- Test/demo data currently on the VPS: "Familie Probst" (children Max 12, Lena 9) with synthetic
  usage events — this is test data, to be distinguished from real dogfooding data once Phase 2 starts.

## Constraints

- **Scope**: Android-only MVP (Backend + Eltern-PWA + Flutter child app + Android agent only) —
  per Scope-Entscheidung 2026-07-07; Windows/iOS/LLM/analytics/monetization paused, not deleted.
- **Structural (D0)**: A pure software agent without Device-Owner/MDM provisioning cannot reliably
  restrict a technically competent child — accepted as an honest structural limit, not a bug.
- **Tech stack**: Backend = Python/FastAPI; DB = PostgreSQL + Redis; Eltern-Portal = React+TS PWA;
  Mobile UI = Flutter/Dart; Android Agent = Kotlin (Accessibility/Device Admin); LLM = Claude API
  (Sonnet, vision, optional pre-check only); Hosting = Hetzner Cloud VPS; CI/CD = GitHub Actions.
- **Security baseline**: TLS via Traefik/Cloudflare, JWT + refresh tokens (Bearer for
  agents/Flutter, httpOnly cookie + CSRF for web), RBAC (Parent/Child/Admin), 90-day usage-data
  retention (not 12mo as originally spec'd), no blanket at-rest encryption (quest photos
  unencrypted, family-scoped access control only).
- **Reopening paused scope**: before resuming any paused area, read `SECURITY_ANALYSIS.md` §4 for
  the known deliberately-open risks in that area first.

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| D0 — agent-on-adversarial-hardware is a structural limit | Software-only agent can't fully constrain a technically competent child without MDM | ✓ Accepted, documented honestly |
| Android-only MVP scope cut (2026-07-07) | Full multi-platform vision was 18-30 person-months; prove core loop via dogfooding first | ✓ Good — this roadmap executes it |
| S1-S9 + A1 + W1 + W2 security fixes | Closed 5 CRITICAL + several HIGH findings from audit before any real dogfooding | ✓ Good — verified via test suites |
| A2/W3 TOTP-on-device left unfixed | Real fix needs challenge/response redesign, not a patch; large separate rework | — Locked, deferred, not re-opened here |
| Offline rule cache left unsigned/unencrypted | Signing without fixing A2/W3 first would be security theater | — Locked, deferred |
| Windows exe-rename bypass left unfixed | Low security gain vs. rework cost; Windows agent paused anyway | — Locked, deferred |
| Dogfood-first, no commercialization push | Market saturated, sketched freemium model likely not solvent | ✓ Good — matches developer's own success metric |

---
*Last updated: 2026-07-07 after initial roadmap creation (ingest-based, brownfield)*
