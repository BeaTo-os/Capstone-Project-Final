import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:university_equipment_mobile/models/models.dart';
import 'package:university_equipment_mobile/services/api_client.dart';
import 'package:university_equipment_mobile/widgets/common.dart';

import 'fake_backend.dart';

void main() {
  group('Validators', () {
    test('required rejects empty and whitespace', () {
      expect(Validators.required('', 'Username'), 'Username is required');
      expect(Validators.required('   ', 'Username'), 'Username is required');
      expect(Validators.required('bea'), isNull);
    });

    test('minLength enforces minimum characters', () {
      expect(Validators.minLength('ab', 3, 'Purpose'), isNotNull);
      expect(Validators.minLength('abc', 3, 'Purpose'), isNull);
    });

    test('positiveInt enforces range', () {
      expect(Validators.positiveInt('0'), isNotNull);
      expect(Validators.positiveInt('x'), isNotNull);
      expect(Validators.positiveInt('3', max: 2), 'Maximum is 2');
      expect(Validators.positiveInt('2', max: 2), isNull);
    });
  });

  group('Model parsing', () {
    test('Equipment.fromJson maps API fields', () {
      final e = Equipment.fromJson(equipmentJson());
      expect(e.assetCode, 'TST-OSC-001');
      expect(e.availableQuantity, 2);
      expect(e.isReservable, isTrue);
      expect(e.statusDisplay, 'Available');
    });

    test('Reservation.fromJson converts timestamps and flags', () {
      final r = Reservation.fromJson(reservationJson());
      expect(r.reference, 'RES-2026-00005');
      expect(r.start, isNotNull);
      expect(r.isCancellable, isTrue);
    });

    test('labelize formats enum codes', () {
      expect(labelize('READY_FOR_ISSUANCE'), 'Ready For Issuance');
    });
  });

  group('ApiClient', () {
    test('login stores token and sends it on later requests', () async {
      final backend = FakeBackend();
      final api = backend.apiClient();
      final user = await api.login('tester', 'pw');
      expect(user.role, 'BORROWER');
      expect(api.hasToken, isTrue);
      expect(await api.tokenStore.read(), 'tok-123');

      final headers = <String, String>{};
      final captured = ApiClient(
        client: MockClient((req) async {
          headers.addAll(req.headers);
          return http.Response('{"id":1,"username":"x"}', 200);
        }),
        tokenStore: MemoryTokenStore()..write('abc'),
        baseUrl: 'http://test.local/api',
      );
      await captured.loadToken();
      await captured.fetchProfile();
      expect(headers['Authorization'], 'Token abc');
    });

    test('invalid login surfaces the server message', () async {
      final api = FakeBackend(failLogin: true).apiClient();
      expect(
        () => api.login('x', 'y'),
        throwsA(isA<ApiException>().having((e) => e.message, 'message', contains('Invalid username or password'))),
      );
    });

    test('401 triggers onUnauthorized for session expiry handling', () async {
      final backend = FakeBackend();
      final api = backend.apiClient();
      await api.login('tester', 'pw');
      var expired = false;
      api.onUnauthorized = () => expired = true;
      backend.unauthorized = true;
      await expectLater(api.equipment(), throwsA(isA<ApiException>().having((e) => e.isUnauthorized, '401', isTrue)));
      expect(expired, isTrue);
    });

    test('network failures are reported as network errors', () async {
      final api = ApiClient(
        client: MockClient((_) async => throw Exception('socket down')),
        tokenStore: MemoryTokenStore(),
        baseUrl: 'http://test.local/api',
      );
      await expectLater(api.equipment(), throwsA(isA<ApiException>().having((e) => e.isNetwork, 'network', isTrue)));
    });

    test('equipment search sends query/filter parameters to the backend', () async {
      final backend = FakeBackend();
      final api = backend.apiClient();
      final page = await api.equipment(search: 'scope', category: 1, condition: 'GOOD', availableOnly: true);
      expect(page.items.single.name, 'Test Oscilloscope');
      final call = backend.calls.last;
      expect(call.query['search'], 'scope');
      expect(call.query['category'], '1');
      expect(call.query['condition'], 'GOOD');
      expect(call.query['available_only'], 'true');
    });

    test('availability check hits backend endpoint with ISO dates', () async {
      final backend = FakeBackend();
      final api = backend.apiClient();
      final res = await api.checkAvailability(
        equipmentId: 1,
        start: DateTime.utc(2026, 12, 1, 1),
        end: DateTime.utc(2026, 12, 1, 5),
        quantity: 1,
      );
      expect(res['available'], isTrue);
      expect(backend.calls.last.query['start'], startsWith('2026-12-01T01:00:00'));
    });
  });
}
