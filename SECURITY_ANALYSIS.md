# Heimdall — Sicherheitsanalyse

**Stand:** 2026-07-06 (nach Umsetzung der Findings aus `PROJEKT-ANALYSE-2026-07-06.md`)

Diese Fassung ersetzt die vorherige Version vollständig. Die vorherige Version beschrieb eine
nie umgesetzte Wunsch-Architektur (client-seitige Familien-Key-Verschlüsselung,
Zero-Knowledge-Proofs für Quest-Fotos) und überging dabei die real gravierendsten Lücken
(Broken Access Control, TOTP-Secret im Klartext, Selbst-Freigabe durch das Kind). Dieses
Dokument beschreibt stattdessen den tatsächlichen Code-Stand: was umgesetzt ist, was bewusst
zurückgestellt wurde und warum, und was als strukturelle Grenze akzeptiert ist.

## 1. Der strukturelle Kern-Widerspruch

Der Agent läuft auf dem Gerät des Kindes — **gegnerisch kontrollierter Hardware**. Alles, was
dort im Klartext liegt, ist mit Root (Android) bzw. lokalem Zugriff (Windows) auslesbar und
veränderbar. Das ist kein Bug, sondern eine strukturelle Grenze:

> Ein rein software-basierter Agent ohne Device-Owner-/MDM-Provisioning kann ein technisch
> versiertes Kind grundsätzlich nicht zuverlässig einschränken.

Diese Grenze wird hier nicht als gelöst behauptet. Wo eine Maßnahme sie nur *verschiebt* statt
*schließt* (z. B. Verschlüsselung, die bei Root-Zugriff auf denselben Schlüssel wieder umgehbar
wäre), steht das explizit dabei.

## 2. Datenklassifizierung (Ist-Zustand)

| Daten | Schutzbedarf | Tatsächlicher Schutz | Wo im Code |
|---|---|---|---|
| **TOTP-Secret** (Eltern-Override) | Kritisch | AES-256-GCM in der DB, serverseitiger `TOTP_ENCRYPTION_KEY` (separat vom JWT-`SECRET_KEY`) | `backend/app/core/crypto.py`, `backend/app/routers/totp.py` |
| **TAN-Codes** | Hoch | Kryptographischer Zufall (`secrets`-Modul), Rate-Limit auf Redeem, Family-Scope-Check | `backend/app/services/tan_service.py`, `backend/app/routers/tans.py` |
| **Device-Token** (Windows) | Kritisch | DPAPI-Verschlüsselung (machine-scope) statt Klartext-JSON | `agents/windows/agent/secure_storage.py` |
| **Device-Token** (Backend-Auth) | Kritisch | Nur SHA-256-Hash in der DB gespeichert (Rohwert nur einmalig bei Registrierung sichtbar) | `backend/app/models/device.py` |
| **JWT Access/Refresh** (Web-Frontend) | Hoch | httpOnly-Cookies statt `localStorage`, CSRF-Schutz (Double-Submit) | `backend/app/core/cookies.py`, `backend/app/core/csrf.py` |
| **Quest-Nachweise** (Fotos) | Hoch | Family-scoped Zugriffskontrolle beim Abruf; keine Verschlüsselung at-rest | `backend/app/routers/uploads.py` |
| **Nutzungsdaten** | Mittel | Family-/Child-Scope-Check auf allen Analytics-Endpoints; automatische Löschung nach 90 Tagen | `backend/app/routers/analytics.py`, `backend/app/main.py` (Cleanup-Job) |
| **PIN** (Kind-Login) | Mittel | Passlib-Hash + Format-Validierung (4–8 Ziffern) | `backend/app/schemas/auth.py`, `backend/app/schemas/user.py` |

**Explizit nicht umgesetzt und auch nicht geplant:** client-seitige Familien-Key-Verschlüsselung,
Zero-Knowledge-Proofs für Fotoverifikation. Die ZKP-Idee der Vorversion ist für Bildinhalts-Prüfung
kryptographisch keine funktionierende Lösung (ein ZKP beweist die Korrektheit einer *Berechnung*
über bekannte Eingaben — nicht, ob ein beliebiges Foto ein aufgeräumtes Zimmer zeigt) und wird
gestrichen.

## 3. Umgesetzte Fixes (2026-07-06)

Reihenfolge nach Schweregrad der ursprünglichen Analyse. Details in den jeweiligen Commit-Messages.

| Finding | Beschreibung | Fix |
|---|---|---|
| **S1** (CRITICAL) | Cross-Family-IDOR im Analytics-Router | Family-/Child-Scope-Check auf allen 3 Endpoints |
| **S2** (CRITICAL) | TOTP-Secret im Klartext in der DB | AES-256-GCM, separater Encryption-Key, Migration für Bestandsdaten |
| **A1** (CRITICAL) | Android-Agent nie mit echtem Device-Token konfiguriert | Kind-Self-Registration-Endpoint + Flutter-Wiring; deckte zusätzlich einen kaputten `AuthProvider.checkAuth()` auf (Kind-Info ging nach App-Neustart verloren) |
| **W1** (CRITICAL) | Windows Remote-Control-Server offen im LAN, ohne Auth | Bind auf `127.0.0.1`, Shared-Secret, nur noch im `--demo`-Modus startbar |
| **W2** (CRITICAL) | Windows Device-Token im Klartext in `%PROGRAMDATA%` | DPAPI-Verschlüsselung (machine-scope) + Best-Effort-ACL |
| **S3** (HIGH) | Kind konnte eigene Quests per KI-Check selbst freigeben | `/llm/verify-proof` auf Eltern beschränkt; Auto-Approve wird nirgends mehr dem Kind zugeschrieben (`reviewer_id=None`) |
| **S4** (MEDIUM) | TAN-Codes mit nicht-kryptographischem `random` | Umstellung auf `secrets` |
| **S5** (MEDIUM) | Rate-Limit-Key ignorierte Reverse-Proxy | `X-Forwarded-For` nur von konfigurierten Trusted Proxies akzeptiert |
| **S6** (MEDIUM) | PIN ohne Format-Validierung | 4–8-stelliges Zifferformat erzwungen (Login, Erstellung, Reset) |
| **S7** (LOW) | Upload-Auslieferung ohne Family-Scope | Family-Prefix im Dateinamen, Zugriffsprüfung beim Abruf |
| **S8** (LOW) | Device-/Portal-Token als WS-Klartextnachricht | Auth über Handshake-Header/Cookie statt Erstnachricht (Android, Windows, Backend, Frontend) |
| **S9** (LOW) | TAN-Redeem ohne eigenes Rate-Limit | 10/Minute ergänzt |
| — | `localStorage`-Tokens im Web-Frontend (XSS-exfiltrierbar) | httpOnly-Cookies + CSRF (Double-Submit), Bearer-Clients (Flutter, Agents) unverändert kompatibel |
| — | Kein serverseitiger Tamper-/Liveness-Alarm | Heartbeat-Watchdog: Alarm an Eltern, wenn ein aktives Gerät >10 Min. nicht mehr meldet |
| — | Cleartext-HTTP in Android-Release-Builds nicht explizit verboten | `networkSecurityConfig` (nur Debug-Build erlaubt `10.0.2.2`/`localhost`) |
| — | Kein CI, keine Dependency-Scans | `.github/workflows/ci.yml` (pytest + `pip-audit` für Backend/Windows-Agent, Build für Frontend), Dependabot für alle 4 Ökosysteme |

## 4. Bekannte, bewusst nicht behobene Risiken

Diese Punkte sind **nicht** vergessen — sie wurden geprüft und aus konkreten Gründen
zurückgestellt. Vor einer Wiederaufnahme der Arbeit an der jeweiligen Komponente hier
nachlesen, nicht neu diskutieren.

### A2 / W3 — TOTP-Secret weiterhin im Klartext auf dem Endgerät (HIGH, offen)
`rule_engine.py` entschlüsselt das TOTP-Secret serverseitig und schickt es weiterhin
unverändert an Android (`OfflineRuleCache.kt`) und Windows (`main.py`), wo es im Klartext
gecacht wird. **Warum nicht gefixt:** Die echte Lösung ist eine Architekturänderung
(serverseitige Challenge/Response statt Secret-Verteilung), kein Verschlüsselungs-Patch — das
Secret darf grundsätzlich nie aufs Kindgerät. Das ist ein größerer, eigenständiger Umbau.

### Offline-Rule-Cache: keine Signatur, keine Verschlüsselung (MEDIUM, offen)
Geprüft und **bewusst nicht umgesetzt**: Eine HMAC-Signatur der gecachten Regeln wurde
durchdacht, aber verworfen, weil sie ohne den A2/W3-Fix keine echte Sicherheit bringt — wer per
Root Zugriff auf die SharedPreferences hat, hat in der Regel auch Zugriff auf das
Device-Token, aus dem sich ein gültiger Signierschlüssel ableiten ließe. Eine
Signatur ohne gleichzeitige Härtung der Token-Speicherung wäre Security-Theater gewesen.
EncryptedSharedPreferences (Android Keystore) für den Cache wäre unabhängig davon sinnvoll,
erfordert aber eine neue Gradle-Abhängigkeit und konnte in dieser Session mangels
Android-Build-Umgebung nicht verifiziert werden.

### Windows: App-Blocking per Executable-Name umgehbar (MEDIUM, offen)
Umbenennen der `.exe` umgeht den Block (`blocker.py`, matched nur auf `proc.name()`). Ein
robusterer Check (z. B. PE-„OriginalFilename"-Metadaten oder Pfad-Matching) wäre eine
Erweiterung des Datenmodells (`app_group_map` kennt nur Name→Gruppe) auf beiden Seiten
(Backend-Schema + Windows-Agent) — kein kleiner Fix, und ein technisch versiertes Kind kann die
Datei ohnehin verschieben/kopieren. Geringer Sicherheitsgewinn im Verhältnis zum Umbau.

### Weitere akzeptierte Endgeräte-Limitierungen (aus der Ursprungsanalyse, ungeprüft/unverändert)
- Tamper-Detection über SharedPrefs-Flag (`AppMonitorService.kt`) ist per Root fälschbar.
- Safe-Mode = kompletter Schutzausfall, wird erkannt, aber nicht verhindert.
- A11y/Device-Admin ohne Re-Enforcement deaktivierbar.
- Systemzeit-Manipulation umgeht Zeitfenster/Daily-Reset/TOTP-Fenster.
- Overlay per `FLAG_NOT_TOUCH_MODAL` umgehbar.
- VPN-Detection erkennt, greift aber nicht durch.
- Windows: Kind kann den Agent per Task-Manager beenden; der neue Heartbeat-Watchdog (Abschnitt 3)
  alarmiert die Eltern *nachträglich*, verhindert das Beenden aber nicht.

Diese Punkte teilen alle dieselbe Wurzel (Abschnitt 1) — ein Software-Agent ohne
Device-Owner-Provisioning kann sie nicht vollständig schließen, nur die Kosten für eine Umgehung
erhöhen.

### Play-Store-Policy-Risiko (offen, keine Code-Änderung möglich)
`AccessibilityService` + `FOREGROUND_SERVICE_SPECIAL_USE` sind Google-seitig streng reguliert;
Parental-Control-Apps werden häufig abgelehnt. Erfordert eine Store-Listing-Deklaration und ggf.
Rücksprache mit Google, kein Code-Fix.

## 5. Empfehlung bei Scope-Erweiterung

Falls die App über den Eigenbedarf hinaus ausgebaut wird (siehe `PROJEKT-ANALYSE-2026-07-06.md`,
Empfehlung: Android-only-MVP + Dogfooding statt Vollausbau):

1. **Vor A2/W3:** Konzept für Challenge/Response-basierte TOTP-Validierung ohne
   Secret-Verteilung an Endgeräte.
2. **Danach erst** Offline-Rule-Cache-Signatur — sie baut auf einer sauberen
   Token-/Secret-Speicherung auf, nicht umgekehrt.
3. **DSFA, AVV mit Anthropic, Rechtsgrundlagen-Dokumentation** — nur falls tatsächlich über den
   Eigenbedarf hinaus kommerzialisiert wird. Für reines Dogfooding in der eigenen Familie nicht
   blockierend, aber auch nicht rechtlich geprüft.

## 6. Monitoring (was heute schon läuft)

- Heartbeat-Watchdog (`backend/app/services/heartbeat_watchdog.py`): Alarm an Eltern bei
  Geräte-Stille >10 Min.
- CI (`​.github/workflows/ci.yml`): Testsuite + `pip-audit` bei jedem Push/PR.
- Dependabot (`.github/dependabot.yml`): wöchentliche Update-PRs für pip (Backend, Windows-Agent),
  npm (Frontend), Gradle (Android), GitHub Actions.

**Nicht vorhanden:** `deploy.yml` deployt weiterhin unconditional bei jedem Push auf `main`, ohne
auf CI-Erfolg zu warten. Das zu koppeln ist eine bewusste, eigene Entscheidung, keine
Nebenwirkung dieser Analyse.
