# Decisions (from ADRs)

Source: `/home/spro/development/Heimdall/SECURITY_ANALYSIS.md` (classified ADR, confidence: medium —
classifier flagged a structural mismatch: this doc reads as a security-audit/status report, not a
classic single-decision ADR, and carries no explicit lock marker; `locked:false` in the classification
JSON). **Per explicit ingest instructions, the deliberately-deferred items in this doc's section 4
("Bekannte, bewusst nicht behobene Risiken") are treated as LOCKED decisions for synthesis purposes,
overriding the classifier's `locked:false`.** Do not re-litigate these without new information.

---

## Structural principle (locked, foundational)

**D0 — Agent-on-adversarial-hardware is an accepted structural limit, not a bug**
- Decision: A pure software agent without Device-Owner/MDM provisioning cannot reliably restrict a
  technically competent child. This is documented as an honest boundary, not claimed as solved.
- Scope: Android agent, Windows agent (all client-side enforcement)
- Status: locked
- source: SECURITY_ANALYSIS.md §1

---

## Implemented fixes (status: accepted/done, non-locked but current state of record)

| ID | Decision | Scope | source |
|---|---|---|---|
| S1 | Cross-family IDOR closed: family/child scope check enforced on all 3 analytics endpoints | Backend analytics router | SECURITY_ANALYSIS.md §3 |
| S2 | TOTP secret encrypted at rest: AES-256-GCM, separate `TOTP_ENCRYPTION_KEY` from JWT secret, migration for existing data | Backend DB / TOTP | SECURITY_ANALYSIS.md §3 |
| A1 | Android agent wired to real device token via child self-registration endpoint + Flutter wiring; also fixed a broken `AuthProvider.checkAuth()` | Android agent / Flutter | SECURITY_ANALYSIS.md §3 |
| W1 | Windows remote-control server bound to `127.0.0.1` + shared secret; only startable in `--demo` mode | Windows agent | SECURITY_ANALYSIS.md §3 |
| W2 | Windows device token encrypted via DPAPI (machine-scope) instead of plaintext | Windows agent | SECURITY_ANALYSIS.md §3 |
| S3 | `/llm/verify-proof` restricted to parent role; auto-approve never attributed to the child (`reviewer_id=None`) | Backend LLM router | SECURITY_ANALYSIS.md §3 |
| S4 | TAN codes generated with `secrets` module instead of non-cryptographic `random` | Backend TAN service | SECURITY_ANALYSIS.md §3 |
| S5 | Rate-limit key now honors `X-Forwarded-For` only from configured trusted proxies | Backend rate limiting | SECURITY_ANALYSIS.md §3 |
| S6 | PIN format enforced (4–8 digits) at login/creation/reset | Backend auth schemas | SECURITY_ANALYSIS.md §3 |
| S7 | Upload delivery gets family-prefix + access check | Backend uploads router | SECURITY_ANALYSIS.md §3 |
| S8 | Device/portal tokens moved out of WS first-message plaintext into handshake header/cookie auth (Android, Windows, backend, frontend) | WebSocket auth, all components | SECURITY_ANALYSIS.md §3 |
| S9 | TAN redeem endpoint given its own rate limit (10/min) | Backend TAN router | SECURITY_ANALYSIS.md §3 |
| — | Web frontend moved off `localStorage` tokens to httpOnly cookies + CSRF (double-submit); Bearer clients (Flutter, agents) unchanged | Frontend auth | SECURITY_ANALYSIS.md §3 |
| — | Heartbeat watchdog added: alerts parents when an active device is silent >10 min | Backend monitoring | SECURITY_ANALYSIS.md §3 |
| — | Android release builds forbid cleartext HTTP via `networkSecurityConfig` (only debug build allows `10.0.2.2`/`localhost`) | Android agent | SECURITY_ANALYSIS.md §3 |
| — | CI added: `.github/workflows/ci.yml` (pytest + `pip-audit`), Dependabot for all 4 ecosystems | CI/CD | SECURITY_ANALYSIS.md §3 |

## Deliberately deferred risks (LOCKED — accepted, do not re-litigate without new info)

| ID | Decision (accepted risk) | Rationale for deferral | Scope | source |
|---|---|---|---|---|
| A2/W3 | TOTP secret still reaches the child device in plaintext (Android `OfflineRuleCache.kt`, Windows `main.py`); rated HIGH, open | Real fix requires a server-side challenge/response architecture, not an encryption patch — the secret must never leave the server. Larger, separate rework. | Android + Windows agents | SECURITY_ANALYSIS.md §4 |
| — | Offline rule cache: no HMAC signature, no encryption | Considered and rejected — a signature without fixing token storage first (A2/W3) would be security theater (anyone with root access to the token can derive a valid signing key too). `EncryptedSharedPreferences` independently worthwhile but unverified this session (no Android build env). | Android agent | SECURITY_ANALYSIS.md §4 |
| — | Windows app-blocking bypassable by renaming the `.exe` (`blocker.py` matches only `proc.name()`) | Fixing requires extending `app_group_map` (name→group) to more robust matching (PE metadata/path) on both backend + agent — not a small fix, and a determined child can move/copy the file regardless. Low security gain vs. rework cost. | Windows agent | SECURITY_ANALYSIS.md §4 |
| — | Accepted device-side limitations (from original audit, unchanged): tamper-detection via SharedPrefs flag is root-fakeable; Safe Mode = full protection outage (detected, not prevented); A11y/Device-Admin can be disabled without re-enforcement; system-clock manipulation bypasses time windows/daily-reset/TOTP window; overlay bypassable via `FLAG_NOT_TOUCH_MODAL`; VPN detection detects but doesn't enforce; Windows — child can kill the agent via Task Manager, heartbeat watchdog only alerts *after the fact*, does not prevent it | All share root cause D0 — cannot be fully closed without device-owner/MDM provisioning, only made costlier to bypass | Android + Windows agents | SECURITY_ANALYSIS.md §4 |
| — | Play Store policy risk: `AccessibilityService` + `FOREGROUND_SERVICE_SPECIAL_USE` are heavily regulated; parental-control apps are frequently rejected | Requires store-listing declaration / Google dialogue, not a code fix | Android agent / Play Store distribution | SECURITY_ANALYSIS.md §4 |

## Recommended sequencing if scope reopens (non-locked guidance)

1. Before A2/W3: design challenge/response TOTP validation without secret distribution to endpoints.
2. Only after that: offline-rule-cache signature (depends on clean token/secret storage, not the reverse).
3. DSFA + AVV-with-Anthropic + legal-basis docs — only if commercialized beyond personal/family use; not blocking for pure family dogfooding.
- source: SECURITY_ANALYSIS.md §5
