import "package:flutter/foundation.dart";

class ApiConfig {
  /// Chrome/web uses this PC. Android emulator uses 10.0.2.2.
  /// Override: flutter run --dart-define=API_BASE=http://YOUR_PC_IP:8000/api
  static const String _fromEnv = String.fromEnvironment("API_BASE");

  static String get baseUrl {
    if (_fromEnv.isNotEmpty) {
      return _fromEnv;
    }
    if (kIsWeb) {
      return "http://127.0.0.1:8000/api";
    }
    return "http://10.0.2.2:8000/api";
  }
}
