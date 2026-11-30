import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:university_equipment_mobile/config/theme.dart';
import 'package:university_equipment_mobile/main.dart';
import 'package:university_equipment_mobile/models/models.dart';
import 'package:university_equipment_mobile/screens/borrowing_screens.dart';
import 'package:university_equipment_mobile/screens/reservation_screens.dart';
import 'package:university_equipment_mobile/services/api_client.dart';

import 'fake_backend.dart';

/// Layout regression tests: walk the app on small / large phones with large text and fail on any
/// framework exception (RenderFlex overflow, layout errors, etc.).
void _noError(WidgetTester tester, String where) {
  final e = tester.takeException();
  if (e != null) fail('Layout exception ($where): ${e is FlutterError ? e.toStringDeep() : e}');
}

void _useScreen(WidgetTester tester, Size size, double textScale) {
  tester.view.physicalSize = size * 2;
  tester.view.devicePixelRatio = 2;
  tester.platformDispatcher.textScaleFactorTestValue = textScale;
  addTearDown(() {
    tester.view.reset();
    tester.platformDispatcher.clearAllTestValues();
  });
}

void main() {
  const sizes = <(String, Size, double)>[
    ('320x640 text x1.3', Size(320, 640), 1.3),
    ('360x740', Size(360, 740), 1.0),
    ('412x915', Size(412, 915), 1.0),
  ];

  for (final role in ['BORROWER', 'CUSTODIAN']) {
    for (final (name, size, scale) in sizes) {
      testWidgets('$role tabs lay out without overflow at $name', (tester) async {
        _useScreen(tester, size, scale);
        await tester.pumpWidget(UniEquipApp(api: FakeBackend(role: role).apiClient()));
        await tester.pumpAndSettle();
        _noError(tester, 'login screen at $name');

        await tester.enterText(find.byKey(const Key('login_username')), 'tester');
        await tester.enterText(find.byKey(const Key('login_password')), 'secret123');
        await tester.ensureVisible(find.byKey(const Key('login_submit'))); // login page scrolls on small screens
        await tester.tap(find.byKey(const Key('login_submit')));
        await tester.pumpAndSettle();
        _noError(tester, 'home at $name');

        final destinations = find.descendant(
          of: find.byType(NavigationBar),
          matching: find.byType(NavigationDestination),
        );
        final count = tester.widgetList(destinations).length;
        expect(count, 5);
        for (var i = 0; i < count; i++) {
          await tester.tap(destinations.at(i));
          await tester.pumpAndSettle();
          _noError(tester, 'tab $i at $name');
        }
      });
    }
  }

  for (final dark in [false, true]) {
    testWidgets('reservation and issue forms lay out at 320px, text x1.3, dark=$dark', (tester) async {
      _useScreen(tester, const Size(320, 640), 1.3);
      final api = FakeBackend().apiClient();
      final equipment = Equipment.fromJson(equipmentJson());
      final reservation = Reservation.fromJson(reservationJson(status: 'APPROVED'));

      Future<void> show(Widget screen) async {
        await tester.pumpWidget(
          Provider<ApiClient>.value(
            value: api,
            child: MaterialApp(
              theme: dark ? AppTheme.dark : AppTheme.light,
              home: screen,
            ),
          ),
        );
        await tester.pumpAndSettle();
      }

      await show(ReservationFormScreen(equipment: equipment));
      _noError(tester, 'reservation form');
      await show(IssueScreen(reservation: reservation));
      _noError(tester, 'issue form');
    });
  }
}
