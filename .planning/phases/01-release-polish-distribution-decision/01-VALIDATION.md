---
phase: 1
slug: release-polish-distribution-decision
status: approved
nyquist_compliant: true
wave_0_complete: false
created: 2026-07-07
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Backend framework** | pytest 9.x + pytest-asyncio, config at `backend/pytest.ini` |
| **Mobile framework** | `flutter_test` (built-in), tests under `mobile/test/` — currently blocked, see Wave 0 |
| **Frontend (Eltern-PWA)** | No test framework installed — manual/curl verification only |
| **Backend quick run** | `cd backend && .venv/bin/python -m pytest -q` |
| **Backend full suite** | Same command — 230 tests, ~42s |
| **Mobile quick run** | `cd mobile && flutter test` (blocked until Flutter SDK upgraded — see Wave 0) |
| **Estimated runtime** | Backend ~42s; mobile unknown until SDK unblocked |

---

## Sampling Rate

- **After every task commit:** For backend-touching tasks, `cd backend && .venv/bin/python -m pytest -q` (none expected this phase). For Flutter-touching tasks (`api_service.dart`, `build.gradle.kts`), `cd mobile && flutter test` once SDK is upgraded.
- **After every plan wave:** Full backend suite + manual browser check for REL-01 + manual device install for REL-03.
- **Before `/gsd:verify-work`:** All three success criteria manually confirmed true (icon warning gone in a real browser, distribution decision doc committed, fresh install verified against production).
- **Max feedback latency:** ~60 seconds (backend suite dominates).

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-0-01 | 00 (Wave 0) | 0 | — | — | Flutter SDK matches pubspec.yaml constraint (`^3.10.4`) | setup | `flutter --version && flutter test` | ❌ W0 — needs upgrade | ⬜ pending |
| 01-01-01 | 01 | 1 | REL-01 | — | `icon-192.png`/`icon-512.png` exist in `frontend/web/public/`, resolve 200 | smoke | `curl -sI https://heimdall.lab.halbewahrheit21.de/icon-192.png \| head -1` | ❌ W0 — script doesn't exist yet | ⬜ pending |
| 01-01-02 | 01 | 1 | REL-01 | — | No PWA-icon console warning | manual | Chrome/Firefox DevTools console check | manual-only | ⬜ pending |
| 01-02-01 | 02 | 1 | REL-03 | T-01-01 | `ApiService.baseUrl` build-time configurable via `String.fromEnvironment` | unit/build | `cd mobile && flutter build apk --release --dart-define=API_BASE_URL=https://heimdall.lab.halbewahrheit21.de/api/v1` | ✅ file exists, needs modification | ⬜ pending |
| 01-02-02 | 02 | 1 | REL-03 | T-01-02 | Release build signed with real (non-debug) keystore | build config | `keytool -list -keystore <release.keystore>` succeeds; `build.gradle.kts` references `signingConfigs.release`, not `debug` | ❌ W0 — keystore doesn't exist yet | ⬜ pending |
| 01-03-01 | 03 | 2 | REL-02 | — | Distribution decision documented with Play Store policy risk explicitly weighed | manual (doc review) | N/A — decision-record deliverable | manual-only | ⬜ pending |
| 01-04-01 | 04 | 2 | REL-03 | — | Fresh self-register → login → first rule sync succeeds end-to-end against production, on real device | integration/manual | Backend auth mechanics: `tests/test_ws_agent_auth.py`, `tests/test_ws_portal_auth.py` (already passing); E2E itself is a manual device checklist | ✅ backend piece exists; ❌ W0 for checklist | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `flutter upgrade` (or equivalent SDK install) — local Flutter 3.32.0/Dart 3.8.0 is older than the project's required Dart `^3.10.4`; `flutter test`/`flutter build` cannot currently run at all. **Blocks all Flutter work in this phase until resolved.**
- [ ] A short curl-based smoke-check script for the two icon URLs (REL-01) — no automated check exists yet.
- [ ] A documented manual E2E checklist for REL-03 (fresh self-register → login → first rule sync) — no automated harness exists for real-device-against-production testing; disproportionate to build one for this scope.
- [ ] Real release keystore generation (`keytool -genkeypair ...`) — required before any properly-signed release APK can be produced for REL-02/REL-03.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|--------------------|
| No PWA-icon console warning | REL-01 | No headless-browser tooling (Playwright/Puppeteer) in this repo; installing one solely for a single console-warning check is disproportionate | Open the deployed Eltern-PWA in Chrome AND Firefox, open DevTools console, confirm no manifest/icon-related warnings |
| Distribution decision documented | REL-02 | This is a decision-record deliverable, not testable code behavior | Review the committed decision doc; confirm it explicitly weighs the AccessibilityService/Play Protect/FOREGROUND_SERVICE_SPECIAL_USE policy risk |
| Fresh install E2E against production | REL-03 | No automated harness for real-device-against-production install/launch/network flows | Physically install the signed release APK on the target Android device (confirm attachment via `adb devices` first), launch, complete self-registration, confirm first rule sync from the parent portal reaches the device |

---

## Notes

- Two blocking code defects were found during research that are prerequisites for REL-03, not optional polish: `ApiService.baseUrl` hardcoded to the Android emulator loopback address, and the release build signed with the debug keystore. Plans MUST address both before attempting the fresh-install verification.
- The Flutter SDK version mismatch (Wave 0) blocks ALL Flutter-touching work in this phase and must be resolved first.
- Full detail and sourcing: see `01-RESEARCH.md` → Validation Architecture, Common Pitfalls, Environment Availability.
