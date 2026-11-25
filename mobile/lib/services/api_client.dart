import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

import '../config/api_config.dart';
import '../models/models.dart';

class ApiException implements Exception {
  final String message;
  final int? statusCode;
  final bool isNetwork;
  ApiException(this.message, {this.statusCode, this.isNetwork = false});

  bool get isUnauthorized => statusCode == 401;

  @override
  String toString() => message;
}

/// Abstraction so tests can swap secure storage for an in-memory store.
abstract class TokenStore {
  Future<String?> read();
  Future<void> write(String token);
  Future<void> clear();
}

class SecureTokenStore implements TokenStore {
  static const _key = 'uems_auth_token';
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  @override
  Future<String?> read() => _storage.read(key: _key);

  @override
  Future<void> write(String token) => _storage.write(key: _key, value: token);

  @override
  Future<void> clear() => _storage.delete(key: _key);
}

class MemoryTokenStore implements TokenStore {
  String? _token;
  @override
  Future<String?> read() async => _token;
  @override
  Future<void> write(String token) async => _token = token;
  @override
  Future<void> clear() async => _token = null;
}

class PageResult<T> {
  final List<T> items;
  final int count;
  final bool hasNext;
  final int? unreadCount;
  PageResult(this.items, this.count, this.hasNext, {this.unreadCount});
}

/// REST client for the Django REST Framework backend (token authentication).
class ApiClient {
  ApiClient({http.Client? client, TokenStore? tokenStore, String? baseUrl})
      : _client = client ?? http.Client(),
        tokenStore = tokenStore ?? SecureTokenStore(),
        baseUrl = baseUrl ?? ApiConfig.baseUrl;

  final http.Client _client;
  final TokenStore tokenStore;
  final String baseUrl;
  String? _token;

  /// Invoked when the server rejects the stored token (HTTP 401).
  void Function()? onUnauthorized;

  Future<void> loadToken() async => _token = await tokenStore.read();
  bool get hasToken => _token != null && _token!.isNotEmpty;

  Uri _uri(String path, [Map<String, dynamic>? query]) {
    final cleanQuery = <String, String>{};
    query?.forEach((k, v) {
      if (v != null && v.toString().isNotEmpty) cleanQuery[k] = v.toString();
    });
    final base = baseUrl.endsWith('/') ? baseUrl.substring(0, baseUrl.length - 1) : baseUrl;
    final p = path.startsWith('/') ? path : '/$path';
    return Uri.parse('$base$p').replace(queryParameters: cleanQuery.isEmpty ? null : cleanQuery);
  }

  Map<String, String> _headers({bool json = true}) => {
        'Accept': 'application/json',
        if (json) 'Content-Type': 'application/json',
        if (_token != null) 'Authorization': 'Token $_token',
      };

  Future<dynamic> _send(Future<http.Response> Function() call, {bool authRequired = true}) async {
    http.Response resp;
    try {
      resp = await call().timeout(const Duration(seconds: 25));
    } on TimeoutException {
      throw ApiException('The server took too long to respond. Please try again.', isNetwork: true);
    } catch (e) {
      throw ApiException(
        'Unable to reach the server. Check your connection and API address ($baseUrl).',
        isNetwork: true,
      );
    }
    dynamic data;
    if (resp.body.isNotEmpty) {
      try {
        data = jsonDecode(utf8.decode(resp.bodyBytes));
      } catch (_) {
        data = null;
      }
    }
    if (resp.statusCode >= 200 && resp.statusCode < 300) return data;

    var message = 'Request failed (HTTP ${resp.statusCode}).';
    if (data is Map && data['message'] != null) {
      message = data['message'].toString();
      final details = data['details'];
      if (details is Map) {
        final parts = <String>[];
        details.forEach((k, v) {
          final text = v is List ? v.join(', ') : v.toString();
          parts.add(k == 'non_field_errors' || k == 'detail' ? text : '$k: $text');
        });
        if (parts.isNotEmpty) message = parts.join('\n');
      } else if (details is List && details.isNotEmpty) {
        message = details.join('\n');
      }
    } else if (data is Map && data['detail'] != null) {
      message = data['detail'].toString();
    }
    if (resp.statusCode == 401 && authRequired) {
      onUnauthorized?.call();
      message = 'Your session has expired. Please sign in again.';
    }
    throw ApiException(message, statusCode: resp.statusCode);
  }

  Future<dynamic> get(String path, {Map<String, dynamic>? query}) =>
      _send(() => _client.get(_uri(path, query), headers: _headers()));

  Future<dynamic> post(String path, {Map<String, dynamic>? body, bool authRequired = true}) => _send(
        () => _client.post(_uri(path), headers: _headers(), body: jsonEncode(body ?? {})),
        authRequired: authRequired,
      );

  Future<dynamic> patch(String path, {Map<String, dynamic>? body}) =>
      _send(() => _client.patch(_uri(path), headers: _headers(), body: jsonEncode(body ?? {})));

  Future<dynamic> postMultipart(
    String path, {
    required Map<String, String> fields,
    Uint8List? fileBytes,
    String fileField = 'return_photo',
    String fileName = 'photo.jpg',
  }) =>
      _send(() async {
        final req = http.MultipartRequest('POST', _uri(path));
        req.headers.addAll(_headers(json: false));
        req.fields.addAll(fields);
        if (fileBytes != null) {
          req.files.add(http.MultipartFile.fromBytes(fileField, fileBytes, filename: fileName));
        }
        final streamed = await req.send();
        return http.Response.fromStream(streamed);
      });

  // ---------------------------------------------------------------- Auth
  Future<AppUser> login(String username, String password) async {
    final data = await post('/auth/login/', body: {'username': username, 'password': password}, authRequired: false);
    _token = data['token'].toString();
    await tokenStore.write(_token!);
    return AppUser.fromJson(Map<String, dynamic>.from(data['user'] as Map));
  }

  Future<void> logout() async {
    try {
      if (hasToken) await post('/auth/logout/');
    } catch (_) {
      // Server unreachable or token already invalid: still clear local session.
    }
    await clearSession();
  }

  Future<void> clearSession() async {
    _token = null;
    await tokenStore.clear();
  }

  Future<AppUser> fetchProfile() async =>
      AppUser.fromJson(Map<String, dynamic>.from(await get('/auth/profile/') as Map));

  Future<AppUser> updateProfile(Map<String, dynamic> body) async =>
      AppUser.fromJson(Map<String, dynamic>.from(await patch('/auth/profile/', body: body) as Map));

  Future<void> changePassword(String current, String next) async {
    final data = await post('/auth/change-password/', body: {'current_password': current, 'new_password': next});
    if (data is Map && data['token'] != null) {
      _token = data['token'].toString();
      await tokenStore.write(_token!);
    }
  }

  // ----------------------------------------------------------- Catalogue
  Future<List<NamedOption>> categories() async {
    final data = await get('/categories/', query: {'page_size': 100, 'is_active': 'true'});
    return _results(data).map((e) => NamedOption.fromJson(e)).toList();
  }

  Future<List<NamedOption>> locations() async {
    final data = await get('/locations/', query: {'is_active': 'true'});
    return _results(data).map((e) => NamedOption.fromJson(e)).toList();
  }

  Future<PageResult<Equipment>> equipment({
    String? search,
    int? category,
    int? location,
    String? condition,
    bool availableOnly = false,
    int page = 1,
  }) async {
    final data = await get('/equipment/', query: {
      'search': search,
      'category': category,
      'location': location,
      'condition': condition,
      'available_only': availableOnly ? 'true' : null,
      'is_active': 'true',
      'page': page,
    });
    return _page(data, Equipment.fromJson);
  }

  Future<Equipment> equipmentDetail(int id) async =>
      Equipment.fromJson(Map<String, dynamic>.from(await get('/equipment/$id/') as Map));

  Future<Equipment> qrLookup(String code) async =>
      Equipment.fromJson(Map<String, dynamic>.from(await get('/equipment/qr-lookup/', query: {'code': code}) as Map));

  Future<Map<String, dynamic>> checkAvailability({
    required int equipmentId,
    required DateTime start,
    required DateTime end,
    int quantity = 1,
  }) async {
    final data = await get('/equipment/$equipmentId/availability/', query: {
      'start': start.toUtc().toIso8601String(),
      'end': end.toUtc().toIso8601String(),
      'quantity': quantity,
    });
    return Map<String, dynamic>.from(data as Map);
  }

  // -------------------------------------------------------- Reservations
  Future<PageResult<Reservation>> reservations({String? status, String? search, int page = 1}) async {
    final data = await get('/reservations/', query: {'status': status, 'search': search, 'page': page});
    return _page(data, Reservation.fromJson);
  }

  Future<Reservation> reservationDetail(int id) async =>
      Reservation.fromJson(Map<String, dynamic>.from(await get('/reservations/$id/') as Map));

  Future<Reservation> createReservation({
    required int equipmentId,
    required DateTime start,
    required DateTime end,
    required String purpose,
    int quantity = 1,
  }) async {
    final data = await post('/reservations/', body: {
      'equipment': equipmentId,
      'requested_start': start.toUtc().toIso8601String(),
      'requested_end': end.toUtc().toIso8601String(),
      'purpose': purpose,
      'quantity': quantity,
    });
    return Reservation.fromJson(Map<String, dynamic>.from(data as Map));
  }

  Future<Reservation> cancelReservation(int id, {String reason = ''}) async => Reservation.fromJson(
      Map<String, dynamic>.from(await post('/reservations/$id/cancel/', body: {'reason': reason}) as Map));

  Future<Reservation> approveReservation(int id, {String remarks = '', bool markReady = false}) async =>
      Reservation.fromJson(Map<String, dynamic>.from(
          await post('/reservations/$id/approve/', body: {'remarks': remarks, 'mark_ready': markReady}) as Map));

  Future<Reservation> rejectReservation(int id, String remarks) async => Reservation.fromJson(
      Map<String, dynamic>.from(await post('/reservations/$id/reject/', body: {'remarks': remarks}) as Map));

  Future<Reservation> markReady(int id, {String remarks = ''}) async => Reservation.fromJson(
      Map<String, dynamic>.from(await post('/reservations/$id/mark-ready/', body: {'remarks': remarks}) as Map));

  // ----------------------------------------------------------- Borrowing
  Future<PageResult<Borrowing>> borrowings({String? status, bool overdueOnly = false, String? search, int page = 1}) async {
    final data = await get('/borrowings/', query: {
      'status': status,
      'overdue_only': overdueOnly ? 'true' : null,
      'search': search,
      'page': page,
    });
    return _page(data, Borrowing.fromJson);
  }

  Future<Borrowing> borrowingDetail(int id) async =>
      Borrowing.fromJson(Map<String, dynamic>.from(await get('/borrowings/$id/') as Map));

  Future<Borrowing> issueEquipment({
    required int reservationId,
    required DateTime expectedReturnAt,
    String? conditionBeforeRelease,
    String accessories = '',
    String remarks = '',
  }) async {
    final data = await post('/borrowings/issue/', body: {
      'reservation_id': reservationId,
      'expected_return_at': expectedReturnAt.toUtc().toIso8601String(),
      'condition_before_release': ?conditionBeforeRelease,
      'accessories_included': accessories,
      'release_remarks': remarks,
    });
    return Borrowing.fromJson(Map<String, dynamic>.from(data as Map));
  }

  Future<Borrowing> processReturn({
    required int borrowingId,
    required String conditionOnReturn,
    String missingAccessories = '',
    bool damageReported = false,
    String damageNotes = '',
    String remarks = '',
    Uint8List? photoBytes,
    String photoName = 'return.jpg',
  }) async {
    final data = await postMultipart(
      '/borrowings/$borrowingId/return/',
      fields: {
        'condition_on_return': conditionOnReturn,
        'missing_accessories': missingAccessories,
        'damage_reported': damageReported ? 'true' : 'false',
        'damage_notes': damageNotes,
        'return_remarks': remarks,
      },
      fileBytes: photoBytes,
      fileName: photoName,
    );
    return Borrowing.fromJson(Map<String, dynamic>.from(data as Map));
  }

  Future<void> sendReminder(int borrowingId) async {
    await post('/borrowings/$borrowingId/remind/');
  }

  // -------------------------------------------------------- Notifications
  Future<PageResult<AppNotification>> notifications({bool unreadOnly = false, int page = 1}) async {
    final data = await get('/notifications/', query: {'is_read': unreadOnly ? 'false' : null, 'page': page});
    return _page(data, AppNotification.fromJson);
  }

  Future<void> markNotificationRead(int id) async {
    await post('/notifications/$id/mark-read/');
  }

  Future<void> markAllNotificationsRead() async {
    await post('/notifications/mark-all-read/');
  }

  // --------------------------------------------------------------- Reports
  Future<DashboardKpis> dashboardKpis() async =>
      DashboardKpis(Map<String, dynamic>.from(await get('/reports/dashboard/') as Map));

  Future<List<Map<String, dynamic>>> auditLogs({int page = 1}) async {
    final data = await get('/audit-logs/', query: {'page': page});
    return _results(data);
  }

  // --------------------------------------------------------------- helpers
  List<Map<String, dynamic>> _results(dynamic data) {
    final list = data is Map ? (data['results'] as List? ?? const []) : (data as List? ?? const []);
    return list.map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  PageResult<T> _page<T>(dynamic data, T Function(Map<String, dynamic>) parser) {
    final items = _results(data).map(parser).toList();
    if (data is Map) {
      return PageResult<T>(
        items,
        (data['count'] as num?)?.toInt() ?? items.length,
        data['next'] != null,
        unreadCount: (data['unread_count'] as num?)?.toInt(),
      );
    }
    return PageResult<T>(items, items.length, false);
  }

  String absoluteMedia(String? path) {
    if (path == null || path.isEmpty) return '';
    if (path.startsWith('http')) return path;
    return '${ApiConfig.mediaOrigin}$path';
  }
}
