import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:university_equipment_mobile/main.dart';
import 'package:university_equipment_mobile/models/models.dart';
import 'package:university_equipment_mobile/screens/reservation_screens.dart';
import 'package:provider/provider.dart';
import 'package:university_equipment_mobile/services/api_client.dart';

import 'fake_backend.dart';

Future<void> _signIn(WidgetTester tester, FakeBackend backend) async {
  await tester.pumpWidget(UniEquipApp(api: backend.apiClient()));
  await tester.pumpAndSettle();
  await tester.enterText(find.byKey(const Key('login_username')), 'tester');
  await tester.enterText(find.byKey(const Key('login_password')), 'secret123');
  await tester.tap(find.byKey(const Key('login_submit')));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('login screen validates required fields', (tester) async {
    await tester.pumpWidget(UniEquipApp(api: FakeBackend().apiClient()));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('login_submit')));
    await tester.pump();
    expect(find.text('Username is required'), findsOneWidget);
    expect(find.text('Password is required'), findsOneWidget);
  });

  testWidgets('failed login shows the server error message', (tester) async {
    final backend = FakeBackend(failLogin: true);
    await _signIn(tester, backend);
    expect(find.byKey(const Key('login_error')), findsOneWidget);
    expect(find.textContaining('Invalid username or password'), findsOneWidget);
  });

  testWidgets('borrower login shows borrower navigation and real dashboard data', (tester) async {
    final backend = FakeBackend(role: 'BORROWER');
    await _signIn(tester, backend);

    expect(backend.called('POST', '/auth/login/'), isTrue);
    expect(find.text('Hello, Bea!'), findsOneWidget);
    expect(find.text('Reservations'), findsWidgets); // bottom nav tab
    expect(find.text('Approvals'), findsNothing); // custodian-only tab
    expect(find.byIcon(Icons.qr_code_scanner), findsOneWidget);

    // Navigate to the equipment catalogue that loads data from the API
    await tester.tap(find.text('Equipment').last);
    await tester.pumpAndSettle();
    expect(find.text('Test Oscilloscope'), findsOneWidget);
    expect(backend.called('GET', '/equipment/'), isTrue);
  });

  testWidgets('custodian login shows staff navigation and KPI cards', (tester) async {
    final backend = FakeBackend(role: 'CUSTODIAN');
    await _signIn(tester, backend);

    expect(find.text('Approvals'), findsOneWidget);
    expect(find.text('Total equipment'), findsOneWidget);
    expect(find.text('11'), findsOneWidget);
    expect(backend.called('GET', '/reports/dashboard/'), isTrue);

    // Approvals tab lists the pending reservation and opens details with approve/reject actions
    await tester.tap(find.text('Approvals').last);
    await tester.pumpAndSettle();
    expect(find.text('RES-2026-00005'), findsWidgets);
    await tester.tap(find.text('RES-2026-00005').first);
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('approve_button')), findsOneWidget);
    expect(find.byKey(const Key('reject_button')), findsOneWidget);
  });

  testWidgets('reservation form enforces purpose validation then submits to API', (tester) async {
    final backend = FakeBackend();
    final api = backend.apiClient();
    final equipment = Equipment.fromJson(equipmentJson());

    await tester.pumpWidget(
      Provider<ApiClient>.value(
        value: api,
        child: MaterialApp(home: ReservationFormScreen(equipment: equipment)),
      ),
    );
    await tester.pumpAndSettle();

    // Purpose is required before submitting
    await tester.ensureVisible(find.byKey(const Key('submit_reservation')));
    await tester.tap(find.byKey(const Key('submit_reservation')));
    await tester.pump();
    expect(find.text('Purpose must be at least 3 characters'), findsOneWidget);
    expect(backend.called('POST', '/reservations/'), isFalse);

    // Availability check is performed by the backend
    await tester.ensureVisible(find.byKey(const Key('check_availability')));
    await tester.tap(find.byKey(const Key('check_availability')));
    await tester.pumpAndSettle();
    expect(find.textContaining('unit(s) available'), findsOneWidget);
    expect(backend.called('GET', '/availability/'), isTrue);

    // Valid submission reaches the API
    await tester.enterText(find.byKey(const Key('purpose_field')), 'Signal analysis lab');
    await tester.ensureVisible(find.byKey(const Key('submit_reservation')));
    await tester.tap(find.byKey(const Key('submit_reservation')));
    await tester.pumpAndSettle();
    expect(backend.called('POST', '/reservations/'), isTrue);
  });

  testWidgets('expired session returns user to the login screen', (tester) async {
    final backend = FakeBackend(role: 'BORROWER');
    await _signIn(tester, backend);
    expect(find.text('Hello, Bea!'), findsOneWidget);

    backend.unauthorized = true;
    await tester.tap(find.text('Equipment').last);
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('login_submit')), findsOneWidget);
    expect(find.textContaining('session has expired'), findsWidgets);
  });
}
