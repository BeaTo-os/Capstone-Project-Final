import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:university_equipment_mobile/services/api_client.dart';

Map<String, dynamic> userJson(String role, {String username = 'tester'}) => {
      'id': role == 'BORROWER' ? 11 : 22,
      'username': username,
      'full_name': role == 'BORROWER' ? 'Bea Borrower' : 'Marco Custodian',
      'first_name': role == 'BORROWER' ? 'Bea' : 'Marco',
      'last_name': role == 'BORROWER' ? 'Borrower' : 'Custodian',
      'email': '$username@univ.edu',
      'role': role,
      'role_display': role == 'BORROWER' ? 'Borrower' : 'Custodian',
      'university_id': '2025-001',
      'department': 'Engineering',
      'phone_number': '',
    };

Map<String, dynamic> equipmentJson({int id = 1, bool reservable = true}) => {
      'id': id,
      'name': 'Test Oscilloscope',
      'asset_code': 'TST-OSC-001',
      'serial_number': 'SN-1',
      'category': 1,
      'category_name': 'Instruments',
      'brand': 'Tektronix',
      'model': 'TBS1052C',
      'description': 'Digital scope',
      'location': 1,
      'location_name': 'Electronics Lab',
      'location_label': 'Electronics Lab (Engineering, 101)',
      'total_quantity': 2,
      'available_quantity': 2,
      'condition': 'EXCELLENT',
      'condition_display': 'Excellent',
      'status': 'AVAILABLE',
      'status_display': 'Available',
      'image': null,
      'qr_identifier': 'UEMS-EQP-ABC123ABC123',
      'is_active': true,
      'is_reservable': reservable,
      'can_manage': false,
    };

Map<String, dynamic> reservationJson({String status = 'PENDING'}) => {
      'id': 5,
      'reference_number': 'RES-2026-00005',
      'equipment': 1,
      'equipment_name': 'Test Oscilloscope',
      'equipment_asset_code': 'TST-OSC-001',
      'equipment_location': 'Electronics Lab',
      'borrower_name': 'Bea Borrower',
      'borrower_university_id': '2025-001',
      'quantity': 1,
      'submitted_at': '2026-11-25T01:00:00Z',
      'requested_start': '2026-12-01T01:00:00Z',
      'requested_end': '2026-12-01T05:00:00Z',
      'purpose': 'Lab experiment',
      'status': status,
      'status_display': status == 'PENDING' ? 'Pending' : status,
      'review_remarks': '',
      'is_cancellable': status == 'PENDING',
      'is_issuable': false,
    };

Map<String, dynamic> paged(List<Map<String, dynamic>> items, {Map<String, dynamic>? extra}) => {
      'count': items.length,
      'next': null,
      'previous': null,
      'results': items,
      ...?extra,
    };

class RecordedCall {
  RecordedCall(this.method, this.path, this.body, this.query);
  final String method;
  final String path;
  final String body;
  final Map<String, String> query;
}

/// Fake DRF backend that answers with realistic payloads and records calls.
class FakeBackend {
  FakeBackend({this.role = 'BORROWER', this.failLogin = false});

  final String role;
  final bool failLogin;
  final List<RecordedCall> calls = [];
  bool unauthorized = false;

  bool called(String method, String pathContains) =>
      calls.any((c) => c.method == method && c.path.contains(pathContains));

  MockClient get client => MockClient((req) async {
        calls.add(RecordedCall(req.method, req.url.path, req.body, req.url.queryParameters));
        final path = req.url.path;
        http.Response json(Object body, [int code = 200]) =>
            http.Response(jsonEncode(body), code, headers: {'content-type': 'application/json'});

        if (unauthorized && !path.contains('/auth/login/')) {
          return json({'error': true, 'status_code': 401, 'message': 'Invalid token.', 'details': {'detail': 'Invalid token.'}}, 401);
        }
        if (path.endsWith('/auth/login/')) {
          if (failLogin) {
            return json({
              'error': true,
              'status_code': 400,
              'message': 'Invalid username or password.',
              'details': {'non_field_errors': ['Invalid username or password.']},
            }, 400);
          }
          return json({'token': 'tok-123', 'user': userJson(role)});
        }
        if (path.endsWith('/auth/profile/')) return json(userJson(role));
        if (path.endsWith('/auth/logout/')) return json({'detail': 'ok'});
        if (path.endsWith('/reports/dashboard/')) {
          return json({
            'total_equipment': 11,
            'available_equipment': 7,
            'reserved_equipment': 1,
            'borrowed_equipment': 2,
            'under_maintenance': 1,
            'inactive_equipment': 0,
            'pending_reservations': 2,
            'approved_reservations': 1,
            'active_borrowings': 2,
            'overdue_transactions': 1,
            'returns_today': 0,
            'utilization_rate': 27.3,
          });
        }
        if (path.endsWith('/categories/')) return json(paged([{'id': 1, 'name': 'Instruments'}]));
        if (path.endsWith('/locations/')) return json(paged([{'id': 1, 'name': 'Electronics Lab'}]));
        if (path.endsWith('/availability/')) {
          return json({'available': true, 'reason': '2 unit(s) available for the requested schedule.'});
        }
        if (path.endsWith('/equipment/') && req.method == 'GET') return json(paged([equipmentJson()]));
        if (path.contains('/equipment/qr-lookup/')) return json(equipmentJson());
        if (RegExp(r'/equipment/\d+/$').hasMatch(path)) return json(equipmentJson());
        if (path.endsWith('/reservations/') && req.method == 'POST') {
          return json(reservationJson(), 201);
        }
        if (path.endsWith('/reservations/')) return json(paged([reservationJson()]));
        if (RegExp(r'/reservations/\d+/approve/$').hasMatch(path)) return json(reservationJson(status: 'APPROVED'));
        if (RegExp(r'/reservations/\d+/$').hasMatch(path)) return json(reservationJson());
        if (path.endsWith('/borrowings/')) return json(paged([]));
        if (path.endsWith('/notifications/')) {
          return json(paged([], extra: {'unread_count': 3}));
        }
        return json({'detail': 'Not found.'}, 404);
      });

  ApiClient apiClient() =>
      ApiClient(client: client, tokenStore: MemoryTokenStore(), baseUrl: 'http://test.local/api');
}
