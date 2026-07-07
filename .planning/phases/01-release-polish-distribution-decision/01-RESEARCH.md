# Phase 1: Release Polish & Distribution Decision - Research

**Researched:** 2026-07-07
**Domain:** PWA static-asset packaging, Android release build/signing/distribution, Google Play platform policy, brownfield deployment verification
**Confidence:** HIGH (all core claims verified directly against this repo's code, or against current official Google documentation)

## Summary

This phase has three independent workstreams, and codebase investigation surfaced **two blocking
code defects that were not visible from the requirement descriptions alone** — the planner must
account for these or REL-03 cannot succeed no matter how the distribution decision (REL-02) comes
out.

1. **REL-01 (PWA icons)** is a small, mechanical fix: `frontend/web/public/manifest.json`
   correctly references `/icon-192.png` and `/icon-512.png`, but neither file exists anywhere in
   the repo `[VERIFIED: filesystem]`. Vite copies `public/` verbatim into `dist/` and the Dockerfile
   copies `dist/` into the nginx image, so once the two PNGs are added to `public/` the fix ships
   automatically on next deploy — no build config changes needed.

2. **REL-02 (distribution decision)** is a real policy decision with two current, verifiable
   Google Play mechanics that change the calculus versus generic "sideload vs. store" folklore:
   Play Protect now actively blocks/warns on **sideloaded** APKs that declare
   `BIND_ACCESSIBILITY_SERVICE` (an accessibility-monitoring app is explicitly *not* eligible for
   the accessibility-tool review exemption `isAccessibilityTool=true`), while the Play Console
   **internal testing track is explicitly exempt from the usual policy/security review** —
   inverting the intuition that "Play Store = more scrutiny, sideload = less friction." A second,
   independent factor (Android Developer Verification, rolling out globally from 2026-09) makes
   plain sideloading via browser/file-manager an increasingly fragile long-term plan, but leaves an
   ADB-install exemption path open.

3. **REL-03 (fresh install against production)** is currently **impossible without a code fix**:
   the Flutter child app's `ApiService.baseUrl` is hardcoded to
   `http://10.0.2.2:8000/api/v1` (the Android emulator's loopback address) `[VERIFIED: code]`, and
   the release build's `network_security_config.xml` explicitly **denies all cleartext traffic**
   `[VERIFIED: code]` — so a release APK built today would fail every network call on install, on
   any real device, against any backend. Additionally, the release `signingConfig` currently
   reuses the **debug** keystore `[VERIFIED: code]`, which blocks any Play Console upload path and
   is bad practice even for pure sideloading. Both must be fixed as part of this phase, not
   discovered as a surprise during REL-03 execution.

**Primary recommendation:** Treat this phase as three ordered workstreams: (1) add two static PNG
icons — trivial; (2) make `ApiService.baseUrl` build-time configurable (Dart
`String.fromEnvironment`/`--dart-define`) pointing at
`https://heimdall.lab.halbewahrheit21.de/api/v1` for release, and generate a real release keystore
— required groundwork, not optional polish; (3) decide distribution via Play Console **internal
testing track** (recommended) rather than raw sideload, given the Play Protect accessibility-service
blocking behavior on sideloaded APKs — then execute a fresh end-to-end install against production
using that path.

## User Constraints

No CONTEXT.md exists for this phase (`has_context: false`) — no locked decisions, discretion
notes, or deferred ideas to carry forward. All recommendations below are proposals for the planner
and Stefan to confirm, not pre-locked choices.

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REL-01 | PWA manifest icon files exist and resolve without console warnings | Confirmed root cause (missing files, manifest already correct); build/deploy pipeline requires no changes — see Architecture Patterns, Code Examples |
| REL-02 | Android distribution path decided and documented, Play Store policy risk explicitly weighed | Current (2026) Play Protect + AccessibilityService + FOREGROUND_SERVICE_SPECIAL_USE + internal-testing-track policy researched and cross-verified against official Google docs — see Standard Stack / Common Pitfalls / Sources |
| REL-03 | Fresh install of parent portal + child app + Android agent succeeds end-to-end against production VPS | Found and documented 2 blocking code defects (hardcoded emulator URL, debug-signed release build) that must be fixed before this can be attempted; existing deployment docs and self-registration API confirmed functional — see Runtime State Inventory / Common Pitfalls |

## Project Constraints (from CLAUDE.md)

No project-root `./CLAUDE.md` exists in this repository. The user's global `~/.claude/CLAUDE.md`
applies session-wide (German communication, self-verify before UAT, Android testing via
`adb`/Motorola Defy, `python3` not `python`, long builds run synchronously) but contains no
project-specific technical directives for Heimdall beyond what's already captured in
`.planning/PROJECT.md` (tech stack, security baseline, locked/deferred risks). No project skills
directory (`.claude/skills/` / `.agents/skills/`) exists in this repo.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| PWA manifest/icon resolution | CDN / Static (nginx serving `dist/`) | Frontend Server (Vite build) | Icons are static assets bundled at build time; nginx serves them directly, no server logic involved |
| Android distribution channel (sideload vs. Play Store) | Browser / Client (device install mechanism) | — | This is an OS/platform-policy decision about how bits reach the device, not an app-tier concern |
| Release build configuration (signing, API base URL, network security config) | Browser / Client (Android build toolchain) | API / Backend (must expose stable HTTPS endpoint) | Build-time config lives entirely in the Android/Flutter build; the backend's only obligation is being reachable at a stable production HTTPS URL |
| Device self-registration (`/children/{id}/devices/self-register`) | API / Backend | Browser / Client (child device calls it) | Already-implemented backend endpoint; fresh-install verification exercises it, does not change it |
| Fresh-install E2E verification (parent portal + child app + agent) | Cross-cutting (all tiers) | — | By definition spans CDN (web), API (backend), and Client (Android) — verification task, not a single-tier fix |

## Standard Stack

### Core
| Component | Version (verified) | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Vite | 7.2.4 `[VERIFIED: package.json]` | Frontend build, copies `public/` → `dist/` verbatim | Already in use; standard behavior for static PWA assets, no plugin needed for this fix |
| Flutter/Dart | Project requires Dart SDK `^3.10.4` (pubspec.yaml) `[VERIFIED: code]`; locally installed Flutter is 3.32.0 / Dart 3.8.0 `[VERIFIED: flutter --version]` | Child app + embedded Android agent | See Environment Availability — local toolchain is too old to even resolve dependencies |
| Android Gradle Plugin | 8.11.1 `[VERIFIED: settings.gradle.kts]` | Android build | Already pinned in repo |
| Kotlin | 2.2.20 `[VERIFIED: settings.gradle.kts]` | Native agent code (AccessibilityService, foreground service) | Already pinned |

### Supporting
| Tool | Purpose | When to Use |
|---------|---------|-------------|
| `keytool` (JDK, already present — OpenJDK 17.0.19 `[VERIFIED: java -version]`) | Generate a real release keystore | Required once, before any Play Console upload or "real" sideload distribution — replaces current debug-signed release build |
| Dart `String.fromEnvironment` / Flutter `--dart-define` | Inject `API_BASE_URL` at build time without hardcoding | Standard Flutter pattern for per-environment (dev/prod) API endpoints; avoids maintaining separate source files per environment |
| ImageMagick `convert` (present at `/usr/bin/convert`) or Inkscape (present at `/usr/bin/inkscape`) `[VERIFIED: which]` | Rasterize a source icon to 192x192 / 512x512 PNG | No existing logo/SVG source asset exists in the repo (`frontend/web/src` has no logo files) — one must be created or sourced, then rasterized |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Manually adding 2 static PNGs to `public/` | `vite-plugin-pwa` (auto-generates icon sizes + full manifest + service worker) | Not recommended for this phase: adds a service worker and offline-caching surface area far beyond what REL-01 asks for (just "no console warning"); pulls in a new dependency for a two-file fix |
| Play Console internal testing track | Play Console closed testing track | Closed testing undergoes normal Play policy review (unlike internal testing) and requires 12 opted-in testers for 14 consecutive days before production access — irrelevant overhead for single-family dogfooding with no intent to reach production/public listing |
| ADB sideload | Browser/file-manager sideload (APK downloaded via link) | Play Protect explicitly flags apps sideloaded via browser/file-manager that declare accessibility permissions as high-risk and may block install outright; ADB-based install is not called out as subject to this specific block in Google's own guidance `[CITED: developers.google.com/android/play-protect/warning-dev-guidance]` |

**Installation:** No new package installations are required for this phase (see Package Legitimacy
Audit below — table is empty by design).

## Package Legitimacy Audit

This phase does not require installing any new third-party packages/libraries. The fixes needed
(static PNG assets, `--dart-define` build flag, Gradle `signingConfigs` block, a real keystore) all
use tooling already present in the repo's existing toolchain (Vite, Flutter/Gradle, JDK `keytool`).

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| — | — | — | — | — | — | No packages proposed |

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
                    ┌─────────────────────────────────────────┐
                    │         Fresh-Install E2E Flow (REL-03)   │
                    └─────────────────────────────────────────┘

  [Parent browser]                [Child Android device]
        │                                  │
        │ 1. Loads Eltern-PWA               │ 4. Installs release APK
        │    GET https://heimdall.lab...    │    (sideload-via-ADB OR
        │    → manifest.json + icons        │     Play internal-test link)
        ▼                                  ▼
  ┌─────────────┐                   ┌──────────────────┐
  │ heimdall-web │ (nginx, static)   │ Flutter child app │
  │  dist/       │                   │ + embedded        │
  │  ├─manifest  │                   │ AccessibilityService
  │  ├─icon-192  │◄── REL-01 fix     │ (same APK, not a  │
  │  └─icon-512  │    (add PNGs)     │  separate binary) │
  └──────┬───────┘                   └─────────┬─────────┘
         │ /api/* proxied via Traefik           │ 2. App launches, calls
         ▼ (priority 20)                        │    ApiService.baseUrl
  ┌──────────────┐                              │    ← REL-03 blocker: currently
  │ heimdall-api │◄─────────────────────────────┘    hardcoded to 10.0.2.2, must
  │  (FastAPI)   │  3. POST /children/{id}/devices/     become build-time env var
  │              │     self-register (rate-limited      pointing at production HTTPS
  │              │     5/hour, already implemented)
  └──────┬───────┘
         │
  ┌──────▼───────┐  ┌────────────┐
  │  Postgres    │  │   Redis    │
  └──────────────┘  └────────────┘
```

### Recommended Project Structure

No new files/folders are needed at the top level. Changes are localized:

```
frontend/web/public/
├── manifest.json        # already correct — no change needed
├── icon-192.png         # NEW — REL-01
└── icon-512.png         # NEW — REL-01

mobile/lib/services/
└── api_service.dart     # MODIFY — replace hardcoded baseUrl with
                          #   String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000/api/v1')

mobile/android/app/
├── build.gradle.kts     # MODIFY — add a real `release` signingConfig
└── <new keystore file>  # NEW — generated via keytool, kept out of git
                          #   (add to .gitignore if not already covered)

docs/local/DEPLOYMENT.md # UPDATE — record distribution decision + fresh-install steps (REL-02, REL-03)
```

### Pattern 1: Build-time environment injection for Flutter API base URL
**What:** Use `String.fromEnvironment('API_BASE_URL', defaultValue: '...')` in Dart, supplied at
build time via `flutter build apk --release --dart-define=API_BASE_URL=https://heimdall.lab.halbewahrheit21.de/api/v1`.
**When to use:** Any time the same codebase must target different backends (emulator dev vs.
production) without maintaining parallel source files or flavors.
**Why this also fixes the native agent side:** `mobile/lib/main.dart` line 249 already derives the
Kotlin `AgentCommunication` server URL from `ApiService.baseUrl.replaceFirst('/api/v1', '')` and
passes it through `MethodChannelHandler` to `AgentCommunication.configure(serverUrl, ...)`, which
persists it in `SharedPreferences` `[VERIFIED: code — AgentCommunication.kt configure() method]`.
Fixing the one Dart constant fixes both the Flutter HTTP client and the native accessibility-service
agent's WebSocket/HTTP target — no Kotlin changes required.
```dart
// mobile/lib/services/api_service.dart — current (broken for release):
static const String baseUrl = 'http://10.0.2.2:8000/api/v1'; // Android emulator -> localhost

// Recommended:
static const String baseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000/api/v1', // dev default unchanged
);
```
```bash
# Release build for production install:
flutter build apk --release \
  --dart-define=API_BASE_URL=https://heimdall.lab.halbewahrheit21.de/api/v1
```

### Pattern 2: Real release signing (replacing debug-signed release builds)
**What:** Generate a dedicated release keystore and wire it into `signingConfigs.release` instead
of reusing `signingConfigs.debug`.
**When to use:** Required before any Play Console upload (Play requires a non-debug signature for
production/testing tracks uploaded as App Bundles/APKs with upload-key management) and strongly
recommended even for pure ADB sideloading (debug keys are not meant to leave a dev machine and are
sometimes flagged by security tooling).
```kotlin
// mobile/android/app/build.gradle.kts — current:
buildTypes {
    release {
        signingConfig = signingConfigs.getByName("debug")
    }
}

// Recommended pattern (keystore path/creds via local.properties or env vars, never committed):
signingConfigs {
    create("release") {
        storeFile = file(System.getenv("HEIMDALL_KEYSTORE_PATH") ?: "release.keystore")
        storePassword = System.getenv("HEIMDALL_KEYSTORE_PASSWORD")
        keyAlias = System.getenv("HEIMDALL_KEY_ALIAS")
        keyPassword = System.getenv("HEIMDALL_KEY_PASSWORD")
    }
}
buildTypes {
    release {
        signingConfig = signingConfigs.getByName("release")
    }
}
```

### Anti-Patterns to Avoid
- **Shipping a "release" build signed with the debug keystore:** blocks the Play Console path
  entirely and is inconsistent with the project's own security-remediation posture (S1-S9 fixes
  already treat production hardening seriously).
- **Hardcoding the production URL directly into `api_service.dart`** instead of using
  `--dart-define`: would silently break local emulator development for the next contributor/session
  and requires a source-code edit + rebuild for every environment switch.
- **Assuming "internal testing track" means a public/discoverable listing:** it does not — testers
  must be added individually by email and the app is invisible to the public Play Store, which
  matches the single-family dogfooding use case exactly `[CITED: support.google.com/googleplay/android-developer/answer/9845334]`.
- **Distributing the APK by having Stefan download it in the device's browser or a messaging app:**
  this is exactly the sideload path Play Protect flags as high-risk for accessibility-permission
  apps — see Common Pitfalls.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PWA icon generation at multiple sizes | A custom multi-size icon export pipeline | `convert`/Inkscape one-off rasterization (already installed) for exactly the 2 sizes the manifest declares | Manifest only declares 192x192 and 512x512 — no need for a maskable-icon or full icon-set pipeline for this phase's scope |
| Per-environment API config | A custom `.env`-reading layer in Dart, or multiple Flutter build flavors | `String.fromEnvironment` + `--dart-define` | This is Flutter's own blessed mechanism for compile-time config; flavors are overkill for a single URL swap |
| Release signing key management | A custom secrets-injection script | Standard Gradle `signingConfigs` reading from env vars/`local.properties` (`local.properties` is already gitignored per the existing `settings.gradle.kts` pattern that reads `flutter.sdk` from it) | Matches the existing project convention already used for the Flutter SDK path |

**Key insight:** every fix needed in this phase already has a first-party, standard mechanism in
the toolchain already in use (Vite static assets, Flutter dart-define, Gradle signingConfigs) — the
work is applying them, not choosing or building new tooling.

## Runtime State Inventory

Not applicable — this phase does not rename, rebrand, or migrate any existing identifiers/data.
(Skipped per trigger condition in the output format.)

## Common Pitfalls

### Pitfall 1: Assuming a locally-built "release" APK is production-ready because it compiles
**What goes wrong:** `flutter build apk --release` succeeds today, producing an APK that installs
and launches — but every network call fails, because `network_security_config.xml` for release
denies cleartext traffic to the hardcoded `http://10.0.2.2` target, and even if it didn't, no real
device can reach `10.0.2.2` (the Android emulator's host-loopback alias).
**Why it happens:** The dev-mode hardcoded URL was never parameterized because all testing so far
happened on the emulator against a local backend.
**How to avoid:** Fix `ApiService.baseUrl` to be build-time configurable (Pattern 1 above) as an
explicit task before attempting REL-03's fresh-install verification.
**Warning signs:** Successful `flutter build apk --release` with zero errors is not sufficient
evidence the app works — must be followed by an actual install + launch + network-call check on
real hardware or a device pointed at the production domain.

### Pitfall 2: Choosing "just sideload it, it's just for my kid" without checking Play Protect behavior
**What goes wrong:** Google Play Protect (part of Google Play Services, active on essentially all
certified Android devices regardless of whether the Play Store app itself is used) actively flags
and can block installation of APKs sideloaded via browser/file-manager that declare
`BIND_ACCESSIBILITY_SERVICE`, treating it as a high-risk permission "frequently abused for
financial fraud" `[CITED: developers.google.com/android/play-protect/warning-dev-guidance]`.
**Why it happens:** This is a relatively recent Play Protect behavior; older "just enable unknown
sources and sideload" mental models predate it.
**How to avoid:** Either (a) install via `adb install` (not called out as subject to this specific
block in Google's guidance, since it bypasses the browser/file-manager sideload vector Play Protect
targets) or (b) use the Play Console internal testing track, which is explicitly exempt from the
usual Play policy/security review `[CITED: support.google.com/googleplay/android-developer/answer/9845334]`
— meaning it likely avoids triggering full accessibility-tool review scrutiny while still installing
through the normal, Play-Protect-trusted Play Store client.
**Warning signs:** A parent tries to install the APK on the child's device via a downloaded link and
sees a Play Protect warning/block screen instead of the normal installer.

### Pitfall 3: Google's incoming Developer Verification requirement quietly changing sideload viability
**What goes wrong:** Starting 2026-09-30 (Brazil, Indonesia, Singapore, Thailand first; global
expansion in 2027) any app installed on a "certified Android device" must come from a verified
developer, with sideloading of unverified-developer apps still possible only via ADB or a new
"advanced flow" requiring explicit risk acknowledgment `[CITED: android-developers.googleblog.com/2026/06/android-developer-verification.html]`.
**Why it happens:** This is a genuinely new, still-rolling-out 2026 policy change, not settled
historical knowledge — flag as time-sensitive.
**How to avoid:** Don't design the distribution decision assuming today's sideload UX is permanent;
document the ADB-install path as the most durable low-friction option since ADB is explicitly
carved out even in the new rollout, and note ADB requires a USB cable/local network connection to
the device at least once for enrollment (matches the household's existing single-family, physically
co-located setup).
**Warning signs:** N/A yet for Germany (not in the first rollout wave) — but re-check before any
future dogfooding-window extension beyond a few months, since the global 2027 expansion timeline is
not yet country-specific for Germany.

### Pitfall 4: Local dev environment can't currently build/test the Flutter app at all
**What goes wrong:** `flutter test` fails immediately with a Dart SDK version solving error — the
locally installed Flutter (3.32.0 / Dart 3.8.0) is older than the project's own
`pubspec.yaml` constraint (`sdk: ^3.10.4`, i.e. Flutter ≥3.44.5) `[VERIFIED: flutter test output]`.
**Why it happens:** The project's Flutter/Dart version was bumped at some point without the local
dev machine's SDK being upgraded to match (no `fvm`/version pinning tool installed either).
**How to avoid:** Add an explicit task (or Wave 0 step) to run `flutter upgrade` (or install a
matching Flutter version via a version manager) before any Flutter build/test work in this phase's
plans — this blocks REL-03 execution entirely until resolved, independent of the API-URL and
signing fixes.
**Warning signs:** `flutter pub get` / `flutter test` / `flutter build apk` all fail at the
dependency-resolution step with "version solving failed."

## Code Examples

### Verifying the current icon gap (already run — for planner/executor reference)
```bash
# Confirms manifest references files that don't exist anywhere in the repo:
find /home/spro/development/Heimdall -iname "icon-192.png" -o -iname "icon-512.png"
# → no output (files do not exist)
cat frontend/web/public/manifest.json   # → references /icon-192.png, /icon-512.png (paths correct)
```

### Verifying the production URL is unreachable in a release build (already run)
```bash
grep -n "baseUrl" mobile/lib/services/api_service.dart
# → static const String baseUrl = 'http://10.0.2.2:8000/api/v1';
cat mobile/android/app/src/main/res/xml/network_security_config.xml
# → <base-config cleartextTrafficPermitted="false" /> (release — denies all cleartext, incl. 10.0.2.2)
```

### Self-registration endpoint already exists and is usable as-is for fresh-install verification
```
POST /children/{child_id}/devices/self-register   (rate-limited 5/hour, require_child auth)
```
Source: `backend/app/routers/devices.py` — no backend changes needed for REL-03; the endpoint is
idempotent per `device_identifier` and already returns a fresh `device_token` on each call.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|---------------|--------|
| "Sideloading is always lower-friction/less-scrutinized than the Play Store" | Play Protect now actively risk-scores and can block sideloaded apps using sensitive permissions (incl. accessibility), while Play Console internal testing is explicitly exempt from standard policy/security review | Ongoing Play Protect hardening (documented in current Google dev guidance, exact rollout date for this specific behavior not pinpointed in sources found) | Inverts the intuitive tradeoff for REL-02 — internal testing track may now be the *lower*-friction, *less*-scrutinized path for this exact use case |
| Any Android device could sideload any APK indefinitely with just a settings toggle | Android Developer Verification requires verified-developer registration for sideloaded apps on certified devices (ADB and an "advanced flow" remain exempt), rolling out from 2026-09-30 in 4 countries, globally from 2027 | Announced/rolling out through 2026 | Doesn't block Germany yet, but changes the multi-year viability calculus for a pure sideload-forever plan |

**Deprecated/outdated:** None directly deprecated within this phase's scope; the two "State of the
Art" rows above are policy-landscape shifts to factor into REL-02's decision rather than deprecated
technical APIs.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | ADB-based installs are not subject to the same Play Protect sideload block as browser/file-manager installs | Common Pitfalls #2, Alternatives Considered | Google's own guidance doesn't explicitly confirm ADB is exempt — it simply doesn't mention ADB in the same breath as the blocked vectors. If ADB installs are also flagged, the recommended distribution path needs re-evaluation before REL-02 is finalized |
| A2 | Play Console internal testing track's review exemption extends in practice to reduce/avoid the accessibility-tool declaration friction, not just general "policy/security review" | Summary, Pattern 1 alternatives | If Google still requires the full accessibility declaration + prominent-disclosure video even for internal-testing-only apps, the "internal testing is lower friction" recommendation is weaker than stated — worth a quick manual check in Play Console's actual UI before committing to this path in REL-02's plan |
| A3 | No existing brand/logo source asset (SVG or high-res PNG) exists anywhere in the repo that could be reused for the PWA icons | Standard Stack (Supporting), Don't Hand-Roll | If Stefan has a logo elsewhere (not in this git repo), a new task to "design an icon" would be unnecessary busywork — confirm before planning icon creation from scratch |

## Open Questions (RESOLVED)

1. **Does Stefan already have a preferred visual identity/logo for "Heimdall" (a shield/watchman
   motif, matching "Wächter der digitalen Welt")?**
   - What we know: manifest.json sets `background_color: #1E1B4B` (dark indigo) and
     `theme_color: #4F46E5` (indigo) — an implied color palette exists, no imagery.
   - What's unclear: whether a specific icon design is expected or a placeholder/generated icon in
     the existing palette is acceptable for dogfooding purposes.
   - Recommendation: default to a simple generated icon (e.g., a shield glyph in the existing
     indigo palette) unless Stefan specifies otherwise — REL-01's bar is "no console warning," not
     brand polish.
   - **RESOLVED:** default shield-glyph icon per `01-UI-SPEC.md`'s Icon Asset Spec, generated and
     rendered during planning of Plan 01-04; Plan 01-04 Task 3 gives Stefan a human-verify
     checkpoint to reject the visual result if unwanted.

2. **Is the Motorola Defy (Android 11, minSdk 26 compatible) the actual target device for REL-03's
   fresh-install verification, or a placeholder/different device for the child?**
   - What we know: global CLAUDE.md references the Motorola Defy as "Android-Testgerät" generally;
     PROJECT.md's `Familie Probst` test data references "Handy (Android)" for Max and "Tablet
     (Android)" for Lena without model specifics.
   - What's unclear: whether the fresh-install verification in this phase happens on the Defy or on
     the actual child-assigned device.
   - Recommendation: confirm with Stefan before the plan schedules a `checkpoint:human-verify` step
     requiring physical device access — per Stefan's own device-status-checking habits, `adb
     devices` should be checked live at execution time rather than assumed.
   - **RESOLVED:** device identity confirmed via Plan 01-06 Task 3's human-verify checkpoint,
     which live-checks `adb devices` and confirms target-device identity with Stefan at execution
     time rather than assuming it here.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Flutter/Dart SDK | Building/testing the child app (REL-03) | ✗ (too old) | Installed: Flutter 3.32.0 / Dart 3.8.0; Required: Dart `^3.10.4` (≈Flutter ≥3.44.5) `[VERIFIED]` | `flutter upgrade`, or install a matching version manually; no other fallback — this blocks all Flutter build/test work until resolved |
| ADB | Installing/verifying on a real Android device | ✓ | adb present at `/usr/bin/adb`, but `adb devices` currently shows no attached device `[VERIFIED]` | Requires the physical device connected (USB or WiFi-ADB) at execution time — per global CLAUDE.md, check `adb devices`/lock state live rather than assuming |
| JDK (for Gradle/keytool) | Android build + release keystore generation | ✓ | OpenJDK 17.0.19 `[VERIFIED]` | — |
| ImageMagick / Inkscape | Rasterizing a new PWA icon | ✓ | `convert` and `inkscape` both present `[VERIFIED]` | — |
| Backend test suite (pytest) | Verifying "230 tests passing" claim from STATE.md | ✓ | 230 collected, 230 passed, 42.07s `[VERIFIED — ran full suite this session]` | — |
| Mobile test suite (flutter test) | Verifying "30 tests passing" claim from STATE.md | ✗ (blocked by SDK mismatch above) | 30 `test(`/`testWidgets(` call sites counted via grep `[VERIFIED: count matches STATE.md claim]`, but `flutter test` itself cannot currently run | Fix Flutter SDK version first, then re-run to confirm the 30 tests still pass (not run this session due to SDK blocker) |
| Windows-agent test suite | STATE.md claims "49 tests passing" | Not directly re-verified | Grep found 33 `def test_` occurrences across 8 files vs. claimed 49 (discrepancy not resolved) | Out of scope for this phase (Windows Agent is paused per Scope-Entscheidung 2026-07-07) — no action needed here, but flag as a minor STATE.md accuracy note, not a Phase 1 blocker |

**Missing dependencies with no fallback:**
- None — the Flutter SDK mismatch has a clear, standard fallback (`flutter upgrade`).

**Missing dependencies with fallback:**
- Flutter/Dart SDK version mismatch — upgrade before Flutter work begins.
- Real Android device for on-device verification — confirm attached via `adb devices` at execution
  time; per global instructions, this is something Claude should check itself rather than asking
  Stefan to report status.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Backend framework | pytest 9.x + pytest-asyncio, config at `backend/pytest.ini` (`testpaths = tests`, `asyncio_mode = auto`) |
| Backend quick run | `cd backend && .venv/bin/python -m pytest -q` (verified: 230 passed in 42.07s this session) |
| Mobile framework | `flutter_test` (built-in), test files under `mobile/test/` | 
| Mobile quick run | `cd mobile && flutter test` — **currently blocked**, see Environment Availability |
| Frontend (Eltern-PWA) | No test framework installed (`package.json` has no jest/vitest/playwright/cypress) `[VERIFIED]` | 
| Frontend quick check | No automated test runner exists for "no console warning" verification — see Wave 0 Gaps |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|--------------------|-------------|
| REL-01 | Icon files resolve with 200 + correct content-type, manifest is valid JSON referencing existing paths | smoke (curl) | `curl -sI https://heimdall.lab.halbewahrheit21.de/icon-192.png \| head -1` (expect `200`) | ❌ Wave 0 — no script exists yet, trivial to add |
| REL-01 | No PWA-icon console warning in an actual browser | manual (Chrome/Firefox DevTools console, both installed per global CLAUDE.md) | N/A — visual/console check | manual-only, justified: no headless-browser tooling (Playwright/Puppeteer) currently in this repo, and installing one solely for a single console-warning check is disproportionate to REL-01's scope |
| REL-02 | Distribution decision documented with policy risk weighed | manual (documentation review) | N/A — this is a decision-record deliverable, not code | manual-only, justified: REL-02 explicitly asks for a *documented decision*, not a testable code behavior |
| REL-03 | Fresh self-registration + login + rule sync succeeds end-to-end against production | integration / manual device test | Backend side: existing `tests/test_ws_agent_auth.py`, `tests/test_ws_portal_auth.py` cover the auth mechanics already (already passing); full E2E (real APK on real device against prod) has no automated harness | ✅ backend piece exists; ❌ Wave 0 for a documented manual E2E checklist |

### Sampling Rate
- **Per task commit:** `cd backend && .venv/bin/python -m pytest -q` for any backend-touching task (none expected in this phase); for Flutter-touching tasks, `flutter test` once the SDK is upgraded.
- **Per wave merge:** Full backend suite (already fast, 42s) + manual browser check for REL-01 + manual device install for REL-03.
- **Phase gate:** All three success criteria manually confirmed true (icon warning gone in a real browser, decision doc committed, fresh install verified against production) before `/gsd:verify-work`.

### Wave 0 Gaps
- [ ] `flutter upgrade` (or equivalent) — required before any Flutter build/test task in this phase's plans (see Pitfall 4)
- [ ] A short curl-based smoke-check script for the two icon URLs — covers REL-01's mechanical half
- [ ] A documented manual E2E checklist for REL-03 (fresh self-register → login → first rule sync) — no automated harness exists for real-device-against-production testing, and building one is disproportionate scope for a single-family dogfooding project
- [ ] Real release keystore generation (`keytool -genkeypair ...`) — not a test, but a required Wave 0 setup step before REL-02/REL-03 can produce an installable, properly-signed release APK

*(Not all-clear: three genuine gaps found, all addressed above.)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-------------------|
| V2 Authentication | No new work this phase | Device self-registration + JWT already implemented and validated (S1-S9, A1 fixes) — out of scope to re-touch here |
| V3 Session Management | No new work this phase | Already covered by prior security-remediation pass |
| V4 Access Control | No new work this phase | `require_child`/`require_parent` dependencies already gate `self-register` correctly |
| V5 Input Validation | N/A | No new user-input surfaces introduced by this phase |
| V6 Cryptography | Yes — release signing key | Standard Android/Java `keytool`-generated keystore; **never** commit the keystore file or its passwords to git — store via env vars/`local.properties` pattern matching the existing `flutter.sdk` convention, or a secrets manager if one already exists for this project (check `.env`/SOPS patterns per global CLAUDE.md before inventing a new secret-storage mechanism) |

### Known Threat Patterns for this phase's stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|----------------------|
| Debug-signed "release" APK distributed as if production-grade | Spoofing / Tampering | Generate and use a real release keystore (Pattern 2); never ship debug-signed builds outside local dev |
| Cleartext API endpoint reachable if `network_security_config.xml` is ever loosened for convenience during REL-03 debugging | Information Disclosure / Tampering | Keep `cleartextTrafficPermitted="false"` in the release config permanently; only the debug-variant config may permit cleartext, and only to loopback/emulator addresses (already correctly scoped this way) |
| Distributing a keystore or its passwords via chat/commit/plaintext file during setup | Information Disclosure | Per global CLAUDE.md: never pass secrets as CLI arguments (shell history) — load from `.env`/`local.properties` into the process environment instead |

## Sources

### Primary (HIGH confidence)
- Direct filesystem/codebase inspection of this repository — `frontend/web/public/manifest.json`,
  `frontend/web/index.html`, `frontend/web/vite.config.ts`, `frontend/web/Dockerfile`,
  `mobile/lib/services/api_service.dart`, `mobile/lib/main.dart`,
  `mobile/android/app/build.gradle.kts`, `mobile/android/app/src/main/AndroidManifest.xml`,
  `mobile/android/app/src/main/kotlin/de/heimdall/heimdall_child/agent/AgentCommunication.kt`,
  `mobile/android/app/src/main/res/xml/network_security_config.xml`,
  `mobile/android/app/src/debug/res/xml/network_security_config.xml`,
  `backend/app/routers/devices.py`, `docs/local/DEPLOYMENT.md`, `SECURITY_ANALYSIS.md`
- Live command execution this session: `flutter --version`, `flutter test` (SDK mismatch
  reproduced), `adb devices`, `java -version`, `which convert inkscape`, full backend `pytest -q`
  run (230/230 passing)
- [Use of the AccessibilityService API - Play Console Help](https://support.google.com/googleplay/android-developer/answer/10964491?hl=en)
- [Set up an open, closed, or internal test - Play Console Help](https://support.google.com/googleplay/android-developer/answer/9845334?hl=en)
- [Developer Guidance for Google Play Protect Warnings - Android Developers](https://developers.google.com/android/play-protect/warning-dev-guidance)
- [Android developer verification - Android Developers](https://developer.android.com/developer-verification)
- [Android Developers Blog: Android developer verification: Building a safer ecosystem together (2026-06)](https://android-developers.googleblog.com/2026/06/android-developer-verification.html)

### Secondary (MEDIUM confidence)
- [Understanding foreground service and full-screen intent requirements - Play Console Help](https://support.google.com/googleplay/android-developer/answer/13392821?hl=en)
- [Permissions and APIs that Access Sensitive Information - Play Console Help](https://support.google.com/googleplay/android-developer/answer/16558241?hl=en)
- [Google sets timeline for Android developer verification enforcement - Help Net Security](https://www.helpnetsecurity.com/2026/06/19/android-developer-verification-rollout-markets/)
- `.planning/intel/decisions.md` and `SECURITY_ANALYSIS.md` §4 (this project's own prior internal
  research, cross-checked against and confirmed consistent with current official Google sources
  above)

### Tertiary (LOW confidence)
- General blog/community coverage of the 12-tester closed-testing policy (primetestlab.com,
  testerscommunity.com) — used only for background context on closed-testing overhead; not relied
  on for any factual claim in this document since internal testing (not closed testing) is the
  recommended path

## Metadata

**Confidence breakdown:**
- Standard stack / code defects (REL-01, REL-03 blockers): HIGH — directly verified by reading code and running commands in this repo this session
- Play Store policy landscape (REL-02): HIGH for the core mechanics (Play Protect sideload blocking, internal-testing review exemption, accessibility-tool ineligibility for monitoring apps) — each cross-verified against official `support.google.com`/`developers.google.com` sources; MEDIUM/flagged-as-assumption for the two items in the Assumptions Log (ADB exemption specificity, internal-testing declaration-friction reduction) since Google's own docs don't state them with 100% explicitness
- Environment availability: HIGH — all figures directly measured this session (pytest run, flutter test failure, which/version checks)

**Research date:** 2026-07-07
**Valid until:** ~14 days for the Play Store policy sections (Android Developer Verification is an
actively-rolling-out 2026 policy — re-check before finalizing REL-02 if more than 2-3 weeks pass);
~30 days for the code-defect findings (stable until someone else touches these files)
