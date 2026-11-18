import "dart:convert";

import "package:flutter/foundation.dart";
import "package:shared_preferences/shared_preferences.dart";

import "../models/models.dart";
import "api_client.dart";

class AuthController extends ChangeNotifier {
  AuthController(this.api);

  static const _tokenKey = "auth_token";
  static const _userKey = "auth_user";

  final ApiClient api;
  UserAccount? user;
  bool ready = false;
  bool busy = false;
  String? error;

  bool get isLoggedIn => api.token != null && user != null;

  Future<void> restoreSession() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString(_tokenKey);
    final rawUser = prefs.getString(_userKey);
    if (token != null && rawUser != null) {
      api.token = token;
      user = UserAccount.fromJson(jsonDecode(rawUser) as Map<String, dynamic>);
      try {
        user = await api.me();
        await _persist();
      } on ApiException {
        await logout(remote: false);
      }
    }
    api.onUnauthorized = () {
      logout(remote: false);
    };
    ready = true;
    notifyListeners();
  }

  Future<bool> login(String username, String password) async {
    return _run(() async {
      final data = await api.login(username.trim(), password);
      _applyAuth(data);
      await _persist();
    });
  }

  Future<bool> register(Map<String, dynamic> payload) async {
    return _run(() async {
      final data = await api.register(payload);
      _applyAuth(data);
      await _persist();
    });
  }

  Future<bool> updateProfile(Map<String, dynamic> payload) async {
    return _run(() async {
      user = await api.updateProfile(payload);
      await _persist();
    });
  }

  Future<void> logout({bool remote = true}) async {
    if (remote && api.token != null) {
      await api.logout();
    }
    api.token = null;
    user = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
    notifyListeners();
  }

  Future<bool> _run(Future<void> Function() action) async {
    busy = true;
    error = null;
    notifyListeners();
    try {
      await action();
      return true;
    } on ApiException catch (e) {
      error = e.message;
      return false;
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  void _applyAuth(Map<String, dynamic> data) {
    api.token = data["token"] as String?;
    user = UserAccount.fromJson(data["user"] as Map<String, dynamic>);
  }

  Future<void> _persist() async {
    final prefs = await SharedPreferences.getInstance();
    if (api.token == null || user == null) {
      return;
    }
    await prefs.setString(_tokenKey, api.token!);
    await prefs.setString(
      _userKey,
      jsonEncode({
        "id": user!.id,
        "username": user!.username,
        "email": user!.email,
        "first_name": user!.firstName,
        "last_name": user!.lastName,
        "role": user!.role,
        "profile": {
          "student_number": user!.profile?.studentNumber,
          "employee_id": user!.profile?.employeeId,
          "course": user!.profile?.course,
          "year_level": user!.profile?.yearLevel,
          "contact_number": user!.profile?.contactNumber,
          "address": user!.profile?.address,
        },
      }),
    );
  }
}
