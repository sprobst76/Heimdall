---
phase: 01-release-polish-distribution-decision
plan: 01
subsystem: infra
tags: [flutter, dart, sdk, toolchain, mobile]

# Dependency graph
requires: []
provides:
  - "Global Flutter SDK at /home/spro/development/flutter upgraded from 3.32.0 (Dart 3.8.0) to 3.44.5 (Dart 3.12.2)"
  - "mobile/pubspec.lock regenerated and dependency-resolvable against the new SDK"
  - "Confirmed working `flutter test` execution (31 tests passing) as a baseline for later Flutter-touching plans"
affects: [01-02, 01-03, 01-06]

# Tech tracking
tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified: [mobile/pubspec.lock]

key-decisions:
  - "Upgraded the single existing global Flutter SDK in place via `flutter upgrade` rather than installing a second SDK/fvm/version manager, preserving the Gradle includeBuild reference in mobile/android/settings.gradle.kts and mobile/android/local.properties' flutter.sdk path"

patterns-established: []

requirements-completed: [REL-03]

# Metrics
duration: 41min
completed: 2026-07-07
---

# Phase 01 Plan 01: Flutter SDK Upgrade Summary

**Upgraded the project's single global Flutter SDK in place from 3.32.0/Dart 3.8.0 to 3.44.5/Dart 3.12.2, unblocking `flutter pub get`/`flutter test` which previously failed with a Dart version-solving error against pubspec.yaml's `^3.10.4` constraint.**

## Performance

- **Duration:** 41 min
- **Started:** 2026-07-07T09:52:00Z
- **Completed:** 2026-07-07T10:33:00Z
- **Tasks:** 2 completed
- **Files modified:** 1 (mobile/pubspec.lock)

## Accomplishments
- `flutter upgrade` run against `/home/spro/development/flutter` (the repo's only referenced SDK, confirmed identical to `mobile/android/local.properties`'s `flutter.sdk` path and the `includeBuild` used by `mobile/android/settings.gradle.kts`) — no second SDK/fvm installed
- `flutter --version` now reports Dart 3.12.2, satisfying pubspec.yaml's `environment: sdk: ^3.10.4` constraint
- `cd mobile && flutter pub get` resolves cleanly (exit 0), regenerating `mobile/pubspec.lock` (5 dependency versions bumped: characters, matcher, material_color_utilities, meta, test_api) — no manual edits
- `cd mobile && flutter test` executes to completion: 31 tests, all passing, exit code 0 — confirms the ~30-test baseline documented in 01-RESEARCH.md is intact and not a collapse

## Task Commits

Each task was committed atomically:

1. **Task 1: Upgrade the Flutter SDK to satisfy pubspec.yaml's Dart constraint** - `fd5d661` (chore)
2. **Task 2: Confirm the mobile test suite executes post-upgrade** - no commit (read-only verification task, no files modified — confirmed via `git status --short` showing no changes after the test run)

**Plan metadata:** (this commit, docs: complete plan)

## Files Created/Modified
- `mobile/pubspec.lock` - Regenerated dependency lockfile against the upgraded Dart 3.12.2 SDK; 5 transitive dependency versions bumped (characters, matcher, material_color_utilities, meta, test_api)

## Decisions Made
- Upgraded the existing global Flutter SDK in place (via `flutter upgrade` on the `stable` channel) rather than introducing a second SDK install or a version manager (fvm), per the plan's explicit instruction — this is the single SDK reference point used by both the `flutter` CLI and the Android Gradle build's `includeBuild("$flutterSdkPath/...")`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Reverted premature REL-03 requirement completion**
- **Found during:** State-update step (`requirements.mark-complete`)
- **Issue:** This plan's frontmatter lists `requirements: [REL-03]`, so the standard state-update
  protocol marked REL-03 ("A fresh install of parent portal + child app + Android agent succeeds
  end-to-end against the production VPS deployment") as fully Complete in REQUIREMENTS.md. That is
  factually wrong — this plan only fixed the local Flutter/Dart SDK version mismatch; the actual
  end-to-end fresh-install verification against production is done by later plans (02/03/06) in
  this phase, which have not run yet.
- **Fix:** Reverted `.planning/REQUIREMENTS.md`'s REL-03 checkbox and Traceability table row back
  to `Pending`. REL-03 should only be marked complete once the fresh-install verification plan(s)
  actually execute and confirm it.
- **Files modified:** `.planning/REQUIREMENTS.md`
- **Committed in:** part of this plan's metadata commit

Otherwise, plan executed exactly as written. `flutter upgrade` on the `stable` channel reached
3.44.5/Dart 3.12.2 on the first attempt; the documented fallback (`flutter channel` check +
`flutter upgrade --force`) was not needed.

## Issues Encountered

None. The upgrade took approximately 35 minutes (Flutter engine artifact downloads + Android/Web/Linux SDK precache + internal `pub upgrade` inside the Flutter repo itself), run synchronously per project convention for long builds. No errors during download, precache, or dependency resolution.

## User Setup Required

None - no external service configuration required. The SDK upgrade fetched from Google's official Flutter distribution infrastructure (same trusted source the SDK originally came from); no new third-party packages were installed.

## Next Phase Readiness

- The Flutter/Dart toolchain mismatch blocking 100% of Flutter build/test work (01-RESEARCH.md Pitfall 4) is resolved.
- Plans 02, 03, and 06 of this phase (build-time API URL fix, release signing, fresh-install verification) can now run `flutter build`/`flutter test` without hitting the version-solving failure.
- No blockers identified for subsequent Flutter-touching plans in this phase.

---
*Phase: 01-release-polish-distribution-decision*
*Completed: 2026-07-07*

## Self-Check: PASSED

- FOUND: `.planning/phases/01-release-polish-distribution-decision/01-01-SUMMARY.md`
- FOUND: `mobile/pubspec.lock`
- FOUND: commit `fd5d661`
