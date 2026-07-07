# Phase 1: Release Polish & Distribution Decision - Pattern Map

**Mapped:** 2026-07-07
**Files analyzed:** 6 (2 new PWA icon assets, 1 Dart service modify, 1 Gradle build modify, 1 generated keystore, 1 doc update)
**Analogs found:** 4 / 6 (2 files — the icon PNGs and the generated keystore — are pure binary/generated artifacts with no "copy code from" analog; their patterns are asset-source and generation-command patterns instead)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|--------------------|------|-----------|-----------------|----------------|
| `frontend/web/public/icon-192.png` | config (static asset) | file-I/O | `mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png` | asset-source-match (no code, but a real 1024x1024 brand-icon source exists to rasterize down from) |
| `frontend/web/public/icon-512.png` | config (static asset) | file-I/O | same as above | asset-source-match |
| `mobile/lib/services/api_service.dart` | service | request-response | itself (in-place edit) — pattern comes from Dart's own `String.fromEnvironment` convention documented in RESEARCH.md, no other file in this repo already uses it | role-match, no in-repo precedent for the `fromEnvironment` idiom itself |
| `mobile/android/app/build.gradle.kts` | config (build) | request-response (build-time, not runtime) | itself (in-place edit) — pattern comes from `mobile/android/settings.gradle.kts`'s existing `local.properties`-reading convention | partial-match (same config-reading idiom, different Gradle file) |
| release keystore file (generated, not committed) | config (secret material) | file-I/O | `mobile/android/.gitignore` (existing `**/*.keystore` / `**/*.jks` rules) confirms the ignore pattern is already in place | exact (no code to write — ignore rule already present, just confirms it) |
| `docs/local/DEPLOYMENT.md` | config (doc) | transform | itself (in-place edit) — existing "Bekannte Probleme & Lösungen" section already has an entry for this exact gap (§5) | exact (same file, established section structure to extend) |

## Pattern Assignments

### `frontend/web/public/icon-192.png` and `icon-512.png` (static asset, file-I/O)

**Analog:** `mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png`

**Why this is the right source:** `file` confirms this is a real 1024x1024 8-bit/color RGB PNG (not
a palette-reduced launcher icon) — the highest-resolution existing brand asset in the repo. The
Android launcher icon at `mobile/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png` is only
192x192 and 8-bit *colormap* (already downsampled), so it should not be used as the rasterization
source — only the iOS 1024x1024 asset has enough resolution headroom for a clean 512x512 output.

**No code pattern to copy** — this is a binary asset, not a source file. The actionable pattern is
the **generation command**, using the already-installed tools from RESEARCH.md's Standard Stack:

```bash
# Rasterize the existing 1024x1024 brand icon down to the two manifest-declared sizes
convert mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png \
  -resize 192x192 frontend/web/public/icon-192.png
convert mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png \
  -resize 512x512 frontend/web/public/icon-512.png
```

**Placement pattern** (confirmed via `frontend/web/vite.config.ts` and `frontend/web/public/manifest.json`):
Vite copies `public/` verbatim into `dist/` — no build config changes needed, manifest already
references `/icon-192.png` and `/icon-512.png` at the correct root-relative paths. Drop the two
files directly into `frontend/web/public/` alongside the existing `manifest.json`.

**Verification pattern** (no existing test harness for this — see RESEARCH.md Wave 0 Gaps):
```bash
curl -sI https://heimdall.lab.halbewahrheit21.de/icon-192.png | head -1   # expect 200
curl -sI https://heimdall.lab.halbewahrheit21.de/icon-512.png | head -1   # expect 200
```

---

### `mobile/lib/services/api_service.dart` (service, request-response)

**Analog:** itself — no in-repo file already uses `String.fromEnvironment`. Full current file read
(`mobile/lib/services/api_service.dart`, 1–60+ lines) shown below for the exact edit site and the
downstream consumer that must NOT need a separate change.

**Current pattern (lines 1-14)** — this is what gets modified:
```dart
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class ApiService {
  static const String baseUrl = 'http://10.0.2.2:8000/api/v1'; // Android emulator -> localhost

  final Dio _dio;
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  ApiService() : _dio = Dio(BaseOptions(
    baseUrl: baseUrl,
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 10),
    headers: {'Content-Type': 'application/json'},
  )) {
```

**Recommended replacement (RESEARCH.md Pattern 1 — apply exactly as documented there):**
```dart
static const String baseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000/api/v1', // dev default unchanged
);
```

**Downstream consumer that auto-fixes with no separate change needed** (`mobile/lib/main.dart:249`):
```dart
serverUrl: ApiService.baseUrl.replaceFirst('/api/v1', ''),
```
This is the only other call site referencing `baseUrl`/`10.0.2.2` in `mobile/lib/` (confirmed via
grep across `mobile/lib/` and `mobile/test/`) — it derives the native `AgentCommunication` WebSocket
target from the same constant, so fixing `api_service.dart` alone fixes both the Dio HTTP client and
the Kotlin agent's server URL. No test file references `baseUrl` directly, so no test-file edits are
implied by this change.

**Build invocation pattern** (from RESEARCH.md, to be added to `docs/local/DEPLOYMENT.md` or a build
script — no existing build script currently invokes `flutter build apk` in this repo):
```bash
flutter build apk --release \
  --dart-define=API_BASE_URL=https://heimdall.lab.halbewahrheit21.de/api/v1
```

---

### `mobile/android/app/build.gradle.kts` (config/build, request-response at build time)

**Analog:** `mobile/android/settings.gradle.kts` (lines 1-9) — establishes the existing
`local.properties`-reading convention already used in this repo for the Flutter SDK path:

```kotlin
// mobile/android/settings.gradle.kts, lines 1-9
pluginManagement {
    val flutterSdkPath =
        run {
            val properties = java.util.Properties()
            file("local.properties").inputStream().use { properties.load(it) }
            val flutterSdkPath = properties.getProperty("flutter.sdk")
            require(flutterSdkPath != null) { "flutter.sdk not set in local.properties" }
            flutterSdkPath
        }
```

**Current pattern to replace** (`mobile/android/app/build.gradle.kts`, lines 30-34):
```kotlin
buildTypes {
    release {
        signingConfig = signingConfigs.getByName("debug")
    }
}
```

**Recommended replacement** (RESEARCH.md Pattern 2 — env-var-based, consistent with the
`local.properties`/env-var convention already used for `flutter.sdk`):
```kotlin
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

**Insertion point:** add the `signingConfigs` block inside the existing `android { ... }` block
(currently spans lines 8-35), before `buildTypes`, matching the existing block ordering
(`defaultConfig` → `buildTypes` in the current file) — insert `signingConfigs` between
`defaultConfig` (ends line 28) and `buildTypes` (starts line 30).

---

### Release keystore (generated, not committed)

**Analog:** `mobile/android/.gitignore` (lines 6, 10-14) — already covers this exactly, no gitignore
edit needed:
```
/local.properties
...
# Remember to never publicly share your keystore.
# See https://flutter.dev/to/reference-keystore
**/*.keystore
**/*.jks
```

**Generation pattern** (from RESEARCH.md Standard Stack — `keytool` already present, OpenJDK 17.0.19):
```bash
keytool -genkeypair -v -keystore release.keystore -alias heimdall \
  -keyalg RSA -keysize 2048 -validity 10000
```
Store the resulting file path/passwords via environment variables consumed by the
`build.gradle.kts` change above (`HEIMDALL_KEYSTORE_PATH`, `HEIMDALL_KEYSTORE_PASSWORD`,
`HEIMDALL_KEY_ALIAS`, `HEIMDALL_KEY_PASSWORD`) — per global CLAUDE.md, never pass these as CLI
arguments (shell history exposure); load from `.env`/`local.properties` into the process
environment instead.

---

### `docs/local/DEPLOYMENT.md` (config/doc, transform)

**Analog:** itself — the file already has an established "Bekannte Probleme & Lösungen" section
with a numbered-problem format, and already contains a stub entry for exactly this phase's icon gap
that should be updated to "gelöst" once REL-01 ships:

**Existing stub to update** (lines 168-169):
```markdown
### 5. PWA-Icons fehlen (offen, kosmetisch)
`manifest.json` referenziert `icon-192.png` und `icon-512.png`, die nicht existieren. Browser zeigt Warning in Console.
```
Pattern for closing out a solved item, matching entries #1-#4 in the same section (e.g. lines
138-148, "Problem" / "Lösung" sub-structure):
```markdown
### 1. Mixed Content / 307 Redirects (gelöst)
**Problem**: ...
**Lösung**: ...
```
Apply the same `(gelöst)` + **Problem**/**Lösung** structure to item #5 once icons are added.

**New sections to add** (REL-02 distribution decision, REL-03 fresh-install checklist) should follow
the existing top-level `##` heading style and German-language convention used throughout this file
(e.g. `## Architektur`, `## Container-Übersicht`, `## Traefik-Routing (Prioritäten)`) — add as new
`##` sections after the existing content (currently ends around the "Fake-Testdaten" section) rather
than interleaving with the deployment/infra-focused sections above them.

**Important framing note:** line 3 of this file states it is intentionally **not** pushed to GitHub
(`docs/local/` is gitignored) — this is where the REL-02 distribution decision and REL-03
fresh-install checklist should live per the existing project convention of keeping
operational/infra detail local-only, separate from any public-facing docs.

---

## Shared Patterns

### Environment-variable-driven build configuration
**Source:** `mobile/android/settings.gradle.kts` (`local.properties` → `flutter.sdk`, lines 1-9)
**Apply to:** Both `mobile/lib/services/api_service.dart` (`--dart-define=API_BASE_URL=...`) and
`mobile/android/app/build.gradle.kts` (`System.getenv("HEIMDALL_KEYSTORE_*")`) — this repo's
established convention is "config that varies per machine/environment is read from
`local.properties` or env vars at build time, never hardcoded." Both new changes should follow this
same idiom even though neither existing call site uses `String.fromEnvironment` yet.

### Secrets never committed
**Source:** `mobile/android/.gitignore` (lines 6, 10-14) + `.gitignore` (line 49, `local.properties`)
**Apply to:** release keystore file and its passwords — already covered by existing ignore rules,
no `.gitignore` change required, only correct usage (write keystore to an already-ignored path,
never commit the `local.properties`/`.env` entries holding its passwords).

### Local-only operational documentation
**Source:** `docs/local/DEPLOYMENT.md` line 3 (`> Dieses Dokument ist lokal und wird NICHT nach
GitHub gepusht`)
**Apply to:** REL-02 (distribution decision) and REL-03 (fresh-install checklist) documentation —
both belong in this same file, not a new top-level doc, consistent with how this project already
separates local operational detail (VPS creds, test logins, family IDs) from anything public.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `mobile/lib/services/api_service.dart`'s `String.fromEnvironment` idiom specifically | service | request-response | No file anywhere in `mobile/lib/` currently uses `String.fromEnvironment` or `--dart-define` — this repo has zero precedent for build-time Dart env injection; RESEARCH.md's documented Dart/Flutter-standard pattern is the only source, not an in-repo analog |

## Metadata

**Analog search scope:** `frontend/web/public/`, `frontend/web/vite.config.ts`, `mobile/lib/`,
`mobile/test/`, `mobile/android/` (build.gradle.kts, settings.gradle.kts, .gitignore,
network_security_config.xml, res/mipmap-*, ios/Runner/Assets.xcassets), `docs/local/DEPLOYMENT.md`
**Files scanned:** ~15 (manifest.json, vite.config.ts, api_service.dart, main.dart, build.gradle.kts,
settings.gradle.kts, 2x .gitignore, network_security_config.xml, ic_launcher.png x2 resolutions,
Icon-App-1024x1024@1x.png, DEPLOYMENT.md full read, mobile/README.md)
**Pattern extraction date:** 2026-07-07
