import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../services/auth_controller.dart";
import "../widgets/auth_shell.dart";
import "register_screen.dart";

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _username = TextEditingController();
  final _password = TextEditingController();

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }
    final auth = context.read<AuthController>();
    final ok = await auth.login(_username.text, _password.text);
    if (!ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(auth.error ?? "Login failed")));
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthController>();
    return AuthShell(
      title: "Log in",
      subtitle: "Request, track, and receive academic records.",
      children: [
        Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              AuthField(
                label: "Username",
                icon: Icons.person_outline_rounded,
                controller: _username,
                textInputAction: TextInputAction.next,
                validator: (value) => value == null || value.trim().isEmpty ? "Required" : null,
              ),
              AuthField(
                label: "Password",
                icon: Icons.lock_outline_rounded,
                controller: _password,
                obscure: true,
                onSubmitted: (_) => _submit(),
                validator: (value) => value == null || value.isEmpty ? "Required" : null,
              ),
              const SizedBox(height: 8),
              AuthPillButton(label: "Log in", busy: auth.busy, onPressed: _submit),
              const SizedBox(height: 10),
              AuthSwitchLink(
                prompt: "Don't have an account?",
                action: "Register here!",
                onTap: () {
                  Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RegisterScreen()));
                },
              ),
            ],
          ),
        ),
      ],
    );
  }
}
