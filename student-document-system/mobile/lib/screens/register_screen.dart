import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../services/auth_controller.dart";
import "../widgets/auth_shell.dart";

const yearLevels = {
  "1st_year": "1st Year",
  "2nd_year": "2nd Year",
  "3rd_year": "3rd Year",
  "4th_year": "4th Year",
  "5th_year": "5th Year",
  "graduate": "Graduate",
};

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _username = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  final _email = TextEditingController();
  final _firstName = TextEditingController();
  final _lastName = TextEditingController();
  final _studentNumber = TextEditingController();
  final _course = TextEditingController();
  final _contact = TextEditingController();
  final _address = TextEditingController();
  String _yearLevel = "1st_year";

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    _confirm.dispose();
    _email.dispose();
    _firstName.dispose();
    _lastName.dispose();
    _studentNumber.dispose();
    _course.dispose();
    _contact.dispose();
    _address.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }
    final auth = context.read<AuthController>();
    final ok = await auth.register({
      "username": _username.text.trim(),
      "password": _password.text,
      "password_confirm": _confirm.text,
      "email": _email.text.trim(),
      "first_name": _firstName.text.trim(),
      "last_name": _lastName.text.trim(),
      "student_number": _studentNumber.text.trim(),
      "course": _course.text.trim(),
      "year_level": _yearLevel,
      "contact_number": _contact.text.trim(),
      "address": _address.text.trim(),
    });
    if (!mounted) {
      return;
    }
    if (ok) {
      Navigator.of(context).pop();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(auth.error ?? "Registration failed")));
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthController>();
    return AuthShell(
      title: "Sign up",
      subtitle: "Create your student records account.",
      onBack: () => Navigator.of(context).maybePop(),
      children: [
        Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _field(_username, "Username", Icons.person_outline_rounded),
              _field(_firstName, "First name", Icons.person_outline_rounded),
              _field(_lastName, "Last name", Icons.person_outline_rounded),
              _field(_studentNumber, "Student number", Icons.badge_outlined),
              _field(_course, "Course / program", Icons.school_outlined),
              AuthDropdown<String>(
                label: "Year level",
                icon: Icons.calendar_month_outlined,
                value: _yearLevel,
                items: [
                  for (final entry in yearLevels.entries)
                    DropdownMenuItem(value: entry.key, child: Text(entry.value)),
                ],
                onChanged: (value) => setState(() => _yearLevel = value ?? _yearLevel),
              ),
              _field(_email, "Email", Icons.email_outlined, requiredField: false, keyboard: TextInputType.emailAddress),
              _field(_contact, "Contact number", Icons.phone_outlined, requiredField: false, keyboard: TextInputType.phone),
              _field(_address, "Address", Icons.location_on_outlined, requiredField: false, maxLines: 2),
              _field(_password, "Password", Icons.lock_outline_rounded, obscure: true),
              _field(_confirm, "Confirm password", Icons.lock_outline_rounded, obscure: true),
              const SizedBox(height: 8),
              AuthPillButton(label: "Sign up", busy: auth.busy, onPressed: _submit),
              const SizedBox(height: 10),
              AuthSwitchLink(
                prompt: "Already have an account?",
                action: "Log in here!",
                onTap: () => Navigator.of(context).maybePop(),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _field(
    TextEditingController controller,
    String label,
    IconData icon, {
    bool requiredField = true,
    bool obscure = false,
    int maxLines = 1,
    TextInputType? keyboard,
  }) {
    return AuthField(
      label: label,
      icon: icon,
      controller: controller,
      obscure: obscure,
      maxLines: maxLines,
      keyboard: keyboard,
      validator: (value) {
        if (!requiredField) {
          return null;
        }
        return value == null || value.trim().isEmpty ? "Required" : null;
      },
    );
  }
}
