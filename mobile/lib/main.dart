import 'dart:io' show Platform;
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:provider/provider.dart';
import 'package:window_manager/window_manager.dart';
import 'services/api_service.dart';
import 'services/mock_api_service.dart';
import 'services/agent_bridge.dart';
import 'providers/auth_provider.dart';
import 'screens/login_screen.dart';
import 'screens/home_screen.dart';
import 'screens/permission_setup_screen.dart';
import 'screens/blocking_overlay_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Windows Desktop: configure window
  if (Platform.isWindows || Platform.isLinux || Platform.isMacOS) {
    await windowManager.ensureInitialized();
    await windowManager.setTitle('Heimdall Kind');
    await windowManager.setMinimumSize(const Size(380, 680));
    await windowManager.setSize(const Size(420, 780));
  }

  // Initialize agent bridge (Android or Windows)
  if (defaultTargetPlatform == TargetPlatform.android || Platform.isWindows) {
    AgentBridge.initialize();
  }

  runApp(const HeimdallRoot());
}

/// Root-Widget das bei Demo-Modus-Wechsel die gesamte App neu aufbaut.
class HeimdallRoot extends StatefulWidget {
  const HeimdallRoot({super.key});

  static _HeimdallRootState? _instance;

  /// Aktiviert den Demo-Modus und baut die App komplett neu auf.
  static void startDemoMode() {
    _instance?._enableDemoMode();
  }

  @override
  State<HeimdallRoot> createState() => _HeimdallRootState();
}

class _HeimdallRootState extends State<HeimdallRoot> {
  bool _emulatorMode = false;
  bool _autoLogin = false;
  int _rebuildKey = 0;

  @override
  void initState() {
    super.initState();
    HeimdallRoot._instance = this;
  }

  void _enableDemoMode() {
    setState(() {
      _emulatorMode = true;
      _autoLogin = true;
      _rebuildKey++;
    });
  }

  @override
  Widget build(BuildContext context) {
    return HeimdallChildApp(
      key: ValueKey(_rebuildKey),
      emulatorMode: _emulatorMode,
      autoLogin: _autoLogin,
      onAutoLoginDone: () => _autoLogin = false,
    );
  }
}

class HeimdallChildApp extends StatelessWidget {
  final bool emulatorMode;
  final bool autoLogin;
  final VoidCallback? onAutoLoginDone;

  const HeimdallChildApp({
    super.key,
    this.emulatorMode = false,
    this.autoLogin = false,
    this.onAutoLoginDone,
  });

  @override
  Widget build(BuildContext context) {
    final apiService = emulatorMode ? MockApiService() : ApiService();

    return MultiProvider(
      providers: [
        Provider<ApiService>.value(value: apiService),
        ChangeNotifierProvider(create: (_) => AuthProvider(apiService)),
      ],
      child: MaterialApp(
        title: 'Heimdall',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF4F46E5),
            brightness: Brightness.light,
          ),
          useMaterial3: true,
          fontFamily: 'Roboto',
        ),
        darkTheme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xFF4F46E5),
            brightness: Brightness.dark,
          ),
          useMaterial3: true,
        ),
        home: AuthGate(
          autoLogin: autoLogin,
          onAutoLoginDone: onAutoLoginDone,
        ),
      ),
    );
  }
}

class AuthGate extends StatefulWidget {
  final bool autoLogin;
  final VoidCallback? onAutoLoginDone;

  const AuthGate({
    super.key,
    this.autoLogin = false,
    this.onAutoLoginDone,
  });

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  bool _permissionsOk = false;
  bool _permissionsChecked = false;
  static const _storage = FlutterSecureStorage();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      if (widget.autoLogin) {
        widget.onAutoLoginDone?.call();
        final auth = context.read<AuthProvider>();
        await auth.login('demo@heimdall.de', 'demo');
      } else {
        context.read<AuthProvider>().checkAuth();
      }
    });
  }

  /// Prüft Berechtigungen und zeigt ggf. den Wizard an.
  Future<void> _checkAndSetupPermissions() async {
    if (_permissionsChecked) return;
    _permissionsChecked = true;

    final isAndroid = defaultTargetPlatform == TargetPlatform.android;
    final isWindows = Platform.isWindows;

    if (!isAndroid && !isWindows) {
      // Unsupported platform (iOS, web, Linux dev) — skip
      setState(() => _permissionsOk = true);
      return;
    }

    try {
      final perms = await AgentBridge.checkPermissions();

      // Platform-spezifische kritische Berechtigungen prüfen
      final bool criticalOk;
      if (isAndroid) {
        criticalOk = (perms['accessibility'] ?? false) &&
            (perms['overlay'] ?? false);
      } else {
        // Windows: monitoring ist immer verfügbar
        criticalOk = perms['monitoring'] ?? false;
      }

      if (criticalOk) {
        if (!widget.autoLogin) await _configureAgent();
        await AgentBridge.startMonitoring();
        if (widget.autoLogin) await _setupDemoBlocking();
        if (mounted) setState(() => _permissionsOk = true);
      } else {
        // Wizard anzeigen
        if (!mounted) return;
        final result = await Navigator.of(context).push<bool>(
          MaterialPageRoute(
            builder: (_) => const PermissionSetupScreen(),
          ),
        );
        if (result == true) {
          if (widget.autoLogin) {
            await _setupDemoBlocking();
          } else {
            await _configureAgent();
          }
        }
        if (mounted) setState(() => _permissionsOk = true);
      }
    } catch (e) {
      debugPrint('Permission check error: $e');
      if (mounted) setState(() => _permissionsOk = true);
    }
  }

  /// Stellt sicher, dass der native Agent einen gueltigen device_token hat.
  ///
  /// Registriert das Geraet beim ersten Aufruf selbst (Kind-Session, kein
  /// Eltern-Pairing noetig — siehe A1) und cached Token/Device-ID lokal,
  /// damit nicht bei jedem Start neu registriert wird.
  Future<void> _configureAgent() async {
    final childId = context.read<AuthProvider>().childId;
    if (childId == null) return;
    final api = context.read<ApiService>();

    try {
      var deviceToken = await _storage.read(key: 'agent_device_token');
      var deviceId = await _storage.read(key: 'agent_device_id');

      if (deviceToken == null || deviceId == null) {
        var deviceIdentifier = await _storage.read(key: 'agent_device_identifier');
        deviceIdentifier ??= _generateDeviceIdentifier();
        await _storage.write(key: 'agent_device_identifier', value: deviceIdentifier);

        final result = await api.registerDeviceSelf(
          childId,
          name: Platform.isWindows ? 'Windows-Geraet' : 'Android-Geraet',
          type: Platform.isWindows ? 'windows' : 'android',
          deviceIdentifier: deviceIdentifier,
        );
        deviceToken = result['device_token'] as String;
        deviceId = (result['device'] as Map)['id'] as String;
        await _storage.write(key: 'agent_device_token', value: deviceToken);
        await _storage.write(key: 'agent_device_id', value: deviceId);
      }

      await AgentBridge.configure(
        serverUrl: ApiService.baseUrl.replaceFirst('/api/v1', ''),
        deviceToken: deviceToken,
        deviceId: deviceId,
      );
    } catch (e) {
      debugPrint('Agent configuration error: $e');
    }
  }

  String _generateDeviceIdentifier() {
    final rand = Random.secure();
    final bytes = List<int>.generate(16, (_) => rand.nextInt(256));
    return bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  }

  Future<void> _setupDemoBlocking() async {
    try {
      await AgentBridge.updateAppGroupMap({
        'com.google.android.youtube': 'streaming',
        'com.google.android.apps.youtube.music': 'streaming',
        'com.instagram.android': 'social',
        'com.instagram.barcelona': 'social',
        'com.whatsapp': 'social',
        'com.android.chrome': 'browser',
        'com.google.android.apps.photos': 'fotos',
      });
      await AgentBridge.blockGroup('streaming');
      await AgentBridge.blockGroup('social');
    } catch (e) {
      debugPrint('Demo blocking setup error: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<AuthProvider>(
      builder: (context, auth, _) {
        if (auth.isLoggedIn) {
          if (!_permissionsOk) {
            // Trigger permission check (einmalig nach Login)
            _checkAndSetupPermissions();
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          }
          return const HomeScreen();
        }
        // Reset wenn ausgeloggt
        _permissionsOk = false;
        _permissionsChecked = false;
        return const LoginScreen();
      },
    );
  }
}
