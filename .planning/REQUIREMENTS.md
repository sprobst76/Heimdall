# Requirements: Heimdall

**Defined:** 2026-07-07
**Core Value:** The quest-loop runs stably in Stefan's own family's daily life — the child actually
uses it, and no critical security incident occurs.

## Already Shipped (Validated — not roadmap scope)

These are implemented and verified (backend 230 tests, windows-agent 49 tests, mobile 30 tests, all
passing, plus live production deployment). Tracked in full in `PROJECT.md` → Requirements →
Validated. Not re-listed with IDs here since they predate this roadmap and require no phase mapping;
included only as context for what "done" already means on this project:

- Core quest/TAN/time-rule loop, rule-engine cascade, vacation/day-type sync, low-usage reward,
  family registration, quest categories/homework + AI pre-check
- Security remediation pass: S1-S9, A1, W1, W2, plus WS-auth/cookie-CSRF/heartbeat/networkSecurityConfig/CI
- Production deployment on VPS via Docker Compose + Traefik

## v1 Requirements

Requirements for the current (forward-looking) roadmap. Each maps to exactly one phase below.

### Release Readiness

- [ ] **REL-01**: PWA manifest icon files exist and resolve without console warnings
- [ ] **REL-02**: Android distribution path (sideload APK vs Play Store internal testing) is
  decided and documented, with Play Store policy risk explicitly weighed
- [ ] **REL-03**: A fresh install of parent portal + child app + Android agent succeeds
  end-to-end against the production VPS deployment

### Dogfooding Launch

- [ ] **DOG-01**: Child's real device is enrolled against the production backend and enforces
  real time-rules (not test/demo data)
- [ ] **DOG-02**: The full quest-loop (Quest → proof → TAN → bonus time) is completed at least
  once in a real (non-test) family session
- [ ] **DOG-03**: No critical security incident occurs during an initial multi-week dogfooding
  window (heartbeat + tamper alerts actively monitored)

### Dogfooding Stabilization

- [ ] **STAB-01**: Real-world bugs/friction surfaced by daily use are logged with an explicit
  fix/defer decision
- [ ] **STAB-02**: Any candidate fix that touches a locked accepted-risk area (A2/W3, offline
  cache signing, Windows exe-rename bypass) is escalated to Stefan for a fresh decision rather
  than silently patched
- [ ] **STAB-03**: Stefan can state whether the core loop is stable enough for continued daily
  use — the project's actual success metric

## v2 Requirements

None currently tracked as "deferred but planned." Everything beyond the Android-only MVP
(Windows Agent, iOS, LLM chat/rule-editor, advanced analytics, device coupling, monetization) is
recorded as **Out of Scope** below rather than v2, because there is no committed intent to resume
it — resumption requires a fresh human decision, not an automatic v2 pass.

## Out of Scope

| Feature | Reason |
|---------|--------|
| Windows Agent further feature development | Paused per Scope-Entscheidung 2026-07-07; security fixes (W1/W2) applied, no further investment pending Android dogfooding results |
| iOS Agent | Paused, never begun; no MVP core value until Android proves out |
| LLM natural-language rule editor + child chatbot | Paused; ongoing API cost, not core value for dogfooding |
| Advanced Analytics / heatmaps / anomaly detection | Paused; no commercialization or analytics-depth goal this milestone |
| Device Coupling (shared time budget across devices) | Paused; not needed for single-child-single-device Android MVP |
| Monetization / Multi-Tenant | Paused; explicit no-commercialization success metric |
| A2/W3 — TOTP secret reaches child device in plaintext | Locked accepted risk (SECURITY_ANALYSIS.md §4); real fix needs server-side challenge/response redesign, not a patch |
| Offline rule cache signing/encryption | Locked accepted risk; signing before fixing A2/W3 would be security theater |
| Windows exe-rename bypass fix | Locked accepted risk; low security gain vs. rework cost |
| 7 accepted device-side limitations (tamper-flag fakeable, Safe Mode outage, A11y/Device-Admin disable, clock manipulation, overlay bypass, VPN detect-only, Windows kill-via-Task-Manager) | Locked; root cause D0, only closable via Device-Owner/MDM provisioning |
| Play Store policy compliance work | Locked/deferred; folded into REL-02 distribution decision rather than treated as its own workstream |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| REL-01 | Phase 1 | Pending |
| REL-02 | Phase 1 | Pending |
| REL-03 | Phase 1 | Pending |
| DOG-01 | Phase 2 | Pending |
| DOG-02 | Phase 2 | Pending |
| DOG-03 | Phase 2 | Pending |
| STAB-01 | Phase 3 | Pending |
| STAB-02 | Phase 3 | Pending |
| STAB-03 | Phase 3 | Pending |

**Coverage:**
- v1 requirements: 9 total
- Mapped to phases: 9
- Unmapped: 0 ✓

---
*Requirements defined: 2026-07-07*
*Last updated: 2026-07-07 after initial roadmap creation*
