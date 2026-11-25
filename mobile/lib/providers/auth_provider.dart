import 'package:material_ui/material_ui.dart';

import '../models/models.dart';
import '../services/api_client.dart';

class AuthProvider extends ChangeNotifier {
  AuthProvider(this.api) {
    api.onUnauthorized = _handleUnauthorized;
  }

  final ApiClient api;
  AppUser? user;
  bool initializing = true;
  bool busy = false;
  String? error;
  String? sessionNotice;

  bool get isLoggedIn => user != null;

  Future<void> bootstrap() async {
    await api.loadToken();
    if (api.hasToken) {
      try {
        user = await api.fetchProfile();
      } on ApiException catch (e) {
        if (e.isUnauthorized) {
          await api.clearSession();
        }
        user = null;
      }
    }
    initializing = false;
    notifyListeners();
  }

  Future<bool> login(String username, String password) async {
    busy = true;
    error = null;
    sessionNotice = null;
    notifyListeners();
    try {
      user = await api.login(username.trim(), password);
      busy = false;
      notifyListeners();
      return true;
    } on ApiException catch (e) {
      error = e.message;
    } catch (e) {
      error = 'Unexpected error: $e';
    }
    busy = false;
    notifyListeners();
    return false;
  }

  Future<void> logout() async {
    await api.logout();
    user = null;
    notifyListeners();
  }

  Future<void> refreshProfile() async {
    user = await api.fetchProfile();
    notifyListeners();
  }

  void _handleUnauthorized() {
    if (user == null) return;
    user = null;
    sessionNotice = 'Your session has expired. Please sign in again.';
    api.clearSession();
    notifyListeners();
  }
}
