# Roadmap: Heimdall

## Overview

Heimdall is not a greenfield build — it's a substantially-built system (~336 files, ~30k LOC:
FastAPI backend, React Eltern-PWA, Flutter child app, Kotlin Android agent, paused Python/Windows
agent) that just went through a major security-remediation pass (5 CRITICAL + several HIGH/MEDIUM
findings fixed, verified by 230 backend / 49 windows-agent / 30 mobile tests, all passing) and is
already deployed to a production VPS. This roadmap covers only the **forward-looking work that
remains** under the Android-only-MVP scope cut (Scope-Entscheidung 2026-07-07): closing the last
known cosmetic/distribution gaps, actually dogfooding the core loop in Stefan's own family, and
stabilizing based on real usage. Windows Agent, iOS, LLM chat, advanced analytics, and monetization
are paused — not deleted, not upcoming phases — and are listed separately below, out of active
scope until a fresh human decision reopens them.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

- [ ] **Phase 1: Release Polish & Distribution Decision** - Close the last known cosmetic gap and decide how the Android agent actually reaches the child's device
- [ ] **Phase 2: Family Dogfooding Launch** - Run the real quest-loop in daily family life on the production deployment
- [ ] **Phase 3: Dogfooding Feedback & Stabilization** - Triage real-world friction without silently reopening locked/paused scope

## Phase Details

### Phase 1: Release Polish & Distribution Decision

**Goal**: The Android-only MVP is cosmetically clean and has a clear, documented path for getting
the agent onto the child's real device.
**Depends on**: Nothing (first phase of this roadmap; builds on the already-shipped,
security-remediated system)
**Requirements**: REL-01, REL-02, REL-03
**Success Criteria** (what must be TRUE):

  1. The React-based Eltern-PWA frontend installs as a PWA without missing-icon console warnings
  2. A documented decision exists for how the Android agent reaches the child's device (sideload
     APK vs Play Store internal testing), with the AccessibilityService/FOREGROUND_SERVICE_SPECIAL_USE
     Play Store policy risk explicitly weighed

  3. A fresh install of parent portal + child app + Android agent succeeds end-to-end against the
     production VPS deployment (not just local/dev)
**Plans**: 6 plans

Plans:
**Wave 1**

- [ ] 01-01-PLAN.md — Wave 0: Upgrade Flutter SDK to satisfy pubspec.yaml's Dart ^3.10.4 constraint
- [ ] 01-02-PLAN.md — REL-03: Make ApiService.baseUrl build-time configurable (--dart-define=API_BASE_URL)
- [ ] 01-03-PLAN.md — REL-03: Generate real release keystore, wire signingConfigs.release
- [ ] 01-04-PLAN.md — REL-01: Add missing PWA manifest icons, deploy, verify no console warning
- [ ] 01-05-PLAN.md — REL-02: Decide and document Android distribution path (ADB vs Play Console)

**Wave 2** *(blocked on Wave 1 completion)*

- [ ] 01-06-PLAN.md — REL-03: Combined release build + fresh-install E2E verification against production

**UI hint**: yes

### Phase 2: Family Dogfooding Launch

**Goal**: The full quest-loop (app-groups + time-rules + Quest → TAN → bonus time) runs in
Stefan's own family's daily life on the real production deployment — not test/demo data.
**Depends on**: Phase 1
**Requirements**: DOG-01, DOG-02, DOG-03
**Success Criteria** (what must be TRUE):

  1. The child's real device is enrolled against the production backend and enforces real
     time-rules

  2. The child can complete a Quest, submit proof, and receive a TAN redeemable for bonus time in
     a real (non-test) session

  3. The parent can review/approve quest proof and manage rules/TANs from the Eltern-PWA
     dashboard without developer intervention

  4. No critical security incident occurs during an initial multi-week dogfooding window
     (heartbeat watchdog + tamper alerts actively monitored)
**Plans**: TBD
**UI hint**: yes

### Phase 3: Dogfooding Feedback & Stabilization

**Goal**: Real-world friction and bugs surfaced by daily family use are captured, triaged, and
fixed (or consciously deferred) — without silently reopening any locked accepted-risk area.
**Depends on**: Phase 2
**Requirements**: STAB-01, STAB-02, STAB-03
**Success Criteria** (what must be TRUE):

  1. Bugs/friction found during real usage are logged with a clear fix/defer decision
  2. Any fix that would touch a locked accepted-risk area (A2/W3 TOTP-on-device, offline rule
     cache signing, Windows exe-rename bypass) is explicitly escalated to Stefan for a fresh
     decision rather than silently patched

  3. After the stabilization window, Stefan can state whether the core loop is stable enough for
     continued daily use — the project's actual success metric
**Plans**: TBD

## Paused / Out of Active Scope

Not phases in this roadmap — no execution is planned against these until a fresh human decision
reopens them. Listed here for visibility only, per Scope-Entscheidung 2026-07-07. Before resuming
any of these, read `SECURITY_ANALYSIS.md` §4 for the known deliberately-open risks in that area.

- **Windows Agent** — security fixes (W1, W2) applied; no further feature development
- **iOS Agent** — never begun
- **LLM natural-language rule editor + child chatbot** (§7) — ongoing API cost, no MVP core value
- **Advanced Analytics / heatmaps / anomaly detection, Device Coupling, Monetization/Multi-Tenant**
  (§9, §14) — no commercialization goal this milestone

- **Locked accepted risks** (do not re-litigate without new information): A2/W3 TOTP-on-device
  plaintext, unsigned/unencrypted offline rule cache, Windows exe-rename bypass, the 7 accepted
  device-side limitations rooted in D0, Play Store policy risk

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Release Polish & Distribution Decision | 0/6 | Not started | - |
| 2. Family Dogfooding Launch | 0/TBD | Not started | - |
| 3. Dogfooding Feedback & Stabilization | 0/TBD | Not started | - |
