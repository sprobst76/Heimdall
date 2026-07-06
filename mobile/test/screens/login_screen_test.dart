import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:provider/provider.dart';
import 'package:heimdall_child/providers/auth_provider.dart';
import 'package:heimdall_child/screens/login_screen.dart';
import 'package:heimdall_child/services/api_service.dart';

class MockApiService extends Mock implements ApiService {}

void main() {
  late MockApiService mockApi;

  setUp(() {
    mockApi = MockApiService();
  });

  Widget createApp() {
    return MaterialApp(
      home: ChangeNotifierProvider(
        create: (_) => AuthProvider(mockApi),
        child: const LoginScreen(),
      ),
    );
  }

  /// LoginScreen defaults to PIN mode — the "E-Mail" segment label is
  /// unambiguous to tap only before the mode switch (the email TextFormField,
  /// labelled the same, doesn't exist yet).
  Future<void> switchToEmailMode(WidgetTester tester) async {
    await tester.tap(find.text('E-Mail'));
    await tester.pumpAndSettle();
  }

  group('LoginScreen', () {
    testWidgets('renders PIN fields by default', (tester) async {
      await tester.pumpWidget(createApp());

      expect(find.text('Familienname'), findsOneWidget);
      expect(find.text('Dein Name'), findsOneWidget);
      expect(find.widgetWithText(TextFormField, 'PIN'), findsOneWidget);
      expect(find.text('Anmelden'), findsOneWidget);
      expect(find.text('HEIMDALL'), findsOneWidget);
    });

    testWidgets('renders email and password fields after switching mode', (tester) async {
      await tester.pumpWidget(createApp());
      await switchToEmailMode(tester);

      expect(find.widgetWithText(TextFormField, 'E-Mail'), findsOneWidget);
      expect(find.widgetWithText(TextFormField, 'Passwort'), findsOneWidget);
      expect(find.text('Anmelden'), findsOneWidget);
    });

    testWidgets('shows validation error on empty submit', (tester) async {
      await tester.pumpWidget(createApp());
      await switchToEmailMode(tester);

      await tester.tap(find.text('Anmelden'));
      await tester.pumpAndSettle();

      expect(find.text('Bitte E-Mail eingeben'), findsOneWidget);
      expect(find.text('Bitte Passwort eingeben'), findsOneWidget);
    });

    testWidgets('shows error message on failed login', (tester) async {
      when(() => mockApi.login('test@test.de', 'wrong'))
          .thenThrow(Exception('401'));

      await tester.pumpWidget(createApp());
      await switchToEmailMode(tester);

      await tester.enterText(
        find.widgetWithText(TextFormField, 'E-Mail'),
        'test@test.de',
      );
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Passwort'),
        'wrong',
      );
      await tester.tap(find.text('Anmelden'));
      await tester.pumpAndSettle();

      expect(
        find.text('Anmeldung fehlgeschlagen. Bitte prüfe deine Zugangsdaten.'),
        findsOneWidget,
      );
    });

    testWidgets('does not show error initially', (tester) async {
      await tester.pumpWidget(createApp());

      expect(
        find.text('Anmeldung fehlgeschlagen. Bitte prüfe deine Zugangsdaten.'),
        findsNothing,
      );
    });
  });
}
