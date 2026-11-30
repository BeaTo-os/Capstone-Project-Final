import "package:flutter/rendering.dart";
import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "config/theme.dart";
import "screens/home_shell.dart";
import "screens/login_screen.dart";
import "services/api_client.dart";
import "services/auth_controller.dart";
import "widgets/app_frame.dart";

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SemanticsBinding.instance.ensureSemantics();
  // Force-hide the DEBUG ribbon (some material_ui / web debug builds ignore the MaterialApp flag alone).
  WidgetsApp.debugAllowBannerOverride = false;
  runApp(StudentDocumentsApp(api: ApiClient()));
}

class StudentDocumentsApp extends StatefulWidget {
  const StudentDocumentsApp({super.key, required this.api});

  final ApiClient api;

  @override
  State<StudentDocumentsApp> createState() => _StudentDocumentsAppState();
}

class _StudentDocumentsAppState extends State<StudentDocumentsApp> {
  late final AuthController _auth = AuthController(widget.api);

  @override
  void initState() {
    super.initState();
    _auth.restoreSession();
  }

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider.value(
      value: _auth,
      child: MaterialApp(
        title: "Student Documents",
        debugShowCheckedModeBanner: false,
        theme: AppTheme.light(),
        builder: (context, child) => AppFrame(child: child ?? const SizedBox.shrink()),
        home: Consumer<AuthController>(
          builder: (context, auth, _) {
            if (!auth.ready) {
              return const Scaffold(body: Center(child: CircularProgressIndicator()));
            }
            if (!auth.isLoggedIn) {
              return const LoginScreen();
            }
            return const HomeShell();
          },
        ),
      ),
    );
  }
}
