import 'package:flutter/foundation.dart';

/// Base URL of the Django REST Framework API.
///
/// Override at build/run time:
///   flutter run --dart-define=API_BASE=http://192.168.1.10:8000/api
class ApiConfig {
  static const String _override = String.fromEnvironment('API_BASE');

  static String get baseUrl {
    if (_override.isNotEmpty) return _override;
    if (kIsWeb) return 'http://127.0.0.1:8000/api';
    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        // Android emulator loopback to host machine.
        return 'http://10.0.2.2:8000/api';
      default:
        return 'http://127.0.0.1:8000/api';
    }
  }

  static String get mediaOrigin {
    final uri = Uri.parse(baseUrl);
    return '${uri.scheme}://${uri.host}${uri.hasPort ? ':${uri.port}' : ''}';
  }
}
