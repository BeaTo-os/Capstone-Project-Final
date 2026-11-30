import "dart:convert";

import "package:http/http.dart" as http;

import "../config/api_config.dart";
import "../models/models.dart";

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({http.Client? httpClient}) : _http = httpClient ?? http.Client();

  final http.Client _http;
  String? token;
  void Function()? onUnauthorized;

  Uri _uri(String path, [Map<String, String>? query]) {
    final base = ApiConfig.baseUrl.endsWith("/")
        ? ApiConfig.baseUrl.substring(0, ApiConfig.baseUrl.length - 1)
        : ApiConfig.baseUrl;
    final uri = Uri.parse("$base$path");
    if (query == null || query.isEmpty) {
      return uri;
    }
    return uri.replace(queryParameters: {...uri.queryParameters, ...query});
  }

  Map<String, String> _headers({bool jsonBody = true}) {
    return {
      "Accept": "application/json",
      if (jsonBody) "Content-Type": "application/json",
      if (token != null && token!.isNotEmpty) "Authorization": "Token $token",
    };
  }

  Future<dynamic> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
    Map<String, String>? query,
  }) async {
    final uri = _uri(path, query);
    final headers = _headers();
    late http.Response response;
    try {
      switch (method) {
        case "GET":
          response = await _http.get(uri, headers: headers);
        case "POST":
          response = await _http.post(uri, headers: headers, body: jsonEncode(body ?? {}));
        case "PATCH":
          response = await _http.patch(uri, headers: headers, body: jsonEncode(body ?? {}));
        default:
          throw ApiException("Unsupported method $method");
      }
    } on http.ClientException {
      throw ApiException(
        "Cannot reach the server at ${ApiConfig.baseUrl}. Start Django with start_backend.bat first.",
      );
    } catch (error) {
      if (error is ApiException) {
        rethrow;
      }
      if (error.runtimeType.toString().contains("Socket")) {
        throw ApiException(
          "Cannot reach the server at ${ApiConfig.baseUrl}. Start Django with start_backend.bat first.",
        );
      }
      rethrow;
    }

    if (response.statusCode == 401) {
      onUnauthorized?.call();
      throw ApiException("Your session expired. Please log in again.", statusCode: 401);
    }
    if (response.statusCode == 204) {
      return null;
    }
    if (response.statusCode >= 400) {
      throw ApiException(_parseError(response), statusCode: response.statusCode);
    }
    if (response.body.isEmpty) {
      return null;
    }
    return jsonDecode(response.body);
  }

  Future<Map<String, dynamic>> login(String username, String password) async {
    final data = await _send("POST", "/auth/login/", body: {
      "username": username,
      "password": password,
    });
    return data as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> register(Map<String, dynamic> payload) async {
    final data = await _send("POST", "/auth/register/", body: payload);
    return data as Map<String, dynamic>;
  }

  Future<void> logout() async {
    try {
      await _send("POST", "/auth/logout/");
    } on ApiException {
      // Token is cleared locally either way.
    }
  }

  Future<UserAccount> me() async {
    final data = await _send("GET", "/auth/me/");
    return UserAccount.fromJson(data as Map<String, dynamic>);
  }

  Future<UserAccount> updateProfile(Map<String, dynamic> payload) async {
    final data = await _send("PATCH", "/profile/me/", body: payload);
    return UserAccount.fromJson(data as Map<String, dynamic>);
  }

  Future<List<DocumentType>> documentTypes() async {
    final data = await _send("GET", "/document-types/");
    return _results(data).map(DocumentType.fromJson).toList();
  }

  Future<DocumentType> documentType(int id) async {
    final data = await _send("GET", "/document-types/$id/");
    return DocumentType.fromJson(data as Map<String, dynamic>);
  }

  Future<List<DocumentRequest>> requests({String? status, String? search}) async {
    final query = <String, String>{};
    if (status != null && status.isNotEmpty) {
      query["status"] = status;
    }
    if (search != null && search.isNotEmpty) {
      query["search"] = search;
    }
    final data = await _send("GET", "/requests/", query: query);
    return _results(data).map(DocumentRequest.fromJson).toList();
  }

  Future<DocumentRequest> requestDetail(int id) async {
    final data = await _send("GET", "/requests/$id/");
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<DocumentRequest> createRequest({
    required int documentTypeId,
    required int copies,
    required String purpose,
  }) async {
    final data = await _send("POST", "/requests/", body: {
      "document_type": documentTypeId,
      "copies": copies,
      "purpose": purpose,
    });
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<DocumentRequest> resubmitRequest(int id) async {
    final data = await _send("POST", "/requests/$id/resubmit/");
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<void> uploadAttachment({
    required int requestId,
    int? requirementId,
    String? filePath,
    List<int>? fileBytes,
    required String fileName,
  }) async {
    final uri = _uri("/requests/$requestId/attachments/");
    final request = http.MultipartRequest("POST", uri);
    request.headers["Authorization"] = "Token $token";
    request.headers["Accept"] = "application/json";
    if (requirementId != null) {
      request.fields["requirement"] = requirementId.toString();
    }
    if (fileBytes != null) {
      request.files.add(http.MultipartFile.fromBytes("file", fileBytes, filename: fileName));
    } else {
      request.files.add(await http.MultipartFile.fromPath("file", filePath!, filename: fileName));
    }
    late final http.Response response;
    try {
      final streamed = await request.send();
      response = await http.Response.fromStream(streamed);
    } catch (_) {
      throw ApiException(
        "Cannot reach the server at ${ApiConfig.baseUrl}. Start Django with start_backend.bat first.",
      );
    }
    if (response.statusCode == 401) {
      onUnauthorized?.call();
      throw ApiException("Your session expired. Please log in again.", statusCode: 401);
    }
    if (response.statusCode >= 400) {
      throw ApiException(_parseError(response), statusCode: response.statusCode);
    }
  }

  Future<List<RequestHistory>> requestHistory(int id) async {
    final data = await _send("GET", "/requests/$id/history/");
    final list = data is List ? data : [];
    return [
      for (final item in list) RequestHistory.fromJson(item as Map<String, dynamic>),
    ];
  }

  Future<DocumentRequest> verifyRequest(int id, {required String decision, String notes = ""}) async {
    final data = await _send("POST", "/requests/$id/verify/", body: {
      "decision": decision,
      "notes": notes,
    });
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<DocumentRequest> returnForCorrection(int id, {required String notes}) async {
    final data = await _send("POST", "/requests/$id/return-for-correction/", body: {
      "notes": notes,
    });
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<DocumentRequest> updateStatus(int id, {required String status, String notes = ""}) async {
    final data = await _send("POST", "/requests/$id/status/", body: {
      "status": status,
      "notes": notes,
    });
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<DocumentRequest> assignRequest(int id, {required int staffId, String notes = ""}) async {
    final data = await _send("POST", "/requests/$id/assign/", body: {
      "staff_id": staffId,
      "notes": notes,
    });
    return DocumentRequest.fromJson(data as Map<String, dynamic>);
  }

  Future<void> releaseRequest(
    int id, {
    required String recipientName,
    required String deliveryMethod,
    String notes = "",
  }) async {
    await _send("POST", "/requests/$id/release/", body: {
      "recipient_name": recipientName,
      "delivery_method": deliveryMethod,
      "notes": notes,
    });
  }

  Future<List<UserAccount>> staffList() async {
    final data = await _send("GET", "/staff/");
    return _results(data).map(UserAccount.fromJson).toList();
  }

  Future<List<AppNotification>> notifications() async {
    final data = await _send("GET", "/notifications/");
    return _results(data).map(AppNotification.fromJson).toList();
  }

  Future<void> markNotificationRead(int id) async {
    await _send("POST", "/notifications/$id/read/");
  }

  List<Map<String, dynamic>> _results(dynamic data) {
    if (data is List) {
      return [for (final item in data) item as Map<String, dynamic>];
    }
    if (data is Map && data["results"] is List) {
      return [for (final item in data["results"] as List) item as Map<String, dynamic>];
    }
    return const [];
  }

  String _parseError(http.Response response) {
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is String) {
        return decoded;
      }
      if (decoded is List) {
        return decoded.join("\n");
      }
      if (decoded is Map) {
        if (decoded["detail"] != null) {
          return decoded["detail"].toString();
        }
        final parts = <String>[];
        decoded.forEach((key, value) {
          if (value is List) {
            parts.add("$key: ${value.join(", ")}");
          } else {
            parts.add("$key: $value");
          }
        });
        if (parts.isNotEmpty) {
          return parts.join("\n");
        }
      }
    } catch (_) {}
    return "Request failed (${response.statusCode}).";
  }
}
