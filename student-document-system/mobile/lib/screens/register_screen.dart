import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../services/auth_controller.dart";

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
    return Scaffold(
      appBar: AppBar(title: const Text("Student registration")),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _field(_username, "Username"),
            _field(_firstName, "First name"),
            _field(_lastName, "Last name"),
            _field(_studentNumber, "Student number"),
            _field(_course, "Course / program"),
            DropdownButtonFormField<String>(
              initialValue: _yearLevel,
              decoration: const InputDecoration(labelText: "Year level"),
              items: [
                for (final entry in yearLevels.entries)
                  DropdownMenuItem(value: entry.key, child: Text(entry.value)),
              ],
              onChanged: (value) => setState(() => _yearLevel = value ?? _yearLevel),
            ),
            const SizedBox(height: 12),
            _field(_email, "Email", requiredField: false, keyboard: TextInputType.emailAddress),
            _field(_contact, "Contact number", requiredField: false),
            _field(_address, "Address", requiredField: false, maxLines: 2),
            _field(_password, "Password", obscure: true),
            _field(_confirm, "Confirm password", obscure: true),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: auth.busy ? null : _submit,
              child: auth.busy
                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Text("Create account"),
            ),
          ],
        ),
      ),
    );
  }

  Widget _field(
    TextEditingController controller,
    String label, {
    bool requiredField = true,
    bool obscure = false,
    int maxLines = 1,
    TextInputType? keyboard,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: TextFormField(
        controller: controller,
        obscureText: obscure,
        maxLines: maxLines,
        keyboardType: keyboard,
        decoration: InputDecoration(labelText: label),
        validator: (value) {
          if (!requiredField) {
            return null;
          }
          return value == null || value.trim().isEmpty ? "Required" : null;
        },
      ),
    );
  }
}
