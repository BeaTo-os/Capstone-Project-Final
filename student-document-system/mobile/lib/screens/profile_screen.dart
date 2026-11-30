import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../services/auth_controller.dart";
import "register_screen.dart";

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _firstName;
  late final TextEditingController _lastName;
  late final TextEditingController _email;
  late final TextEditingController _course;
  late final TextEditingController _contact;
  late final TextEditingController _address;
  String _yearLevel = "1st_year";

  @override
  void initState() {
    super.initState();
    final user = context.read<AuthController>().user;
    _firstName = TextEditingController(text: user?.firstName ?? "");
    _lastName = TextEditingController(text: user?.lastName ?? "");
    _email = TextEditingController(text: user?.email ?? "");
    _course = TextEditingController(text: user?.profile?.course ?? "");
    _contact = TextEditingController(text: user?.profile?.contactNumber ?? "");
    _address = TextEditingController(text: user?.profile?.address ?? "");
    _yearLevel = user?.profile?.yearLevel?.isNotEmpty == true ? user!.profile!.yearLevel! : "1st_year";
  }

  @override
  void dispose() {
    _firstName.dispose();
    _lastName.dispose();
    _email.dispose();
    _course.dispose();
    _contact.dispose();
    _address.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }
    final auth = context.read<AuthController>();
    final ok = await auth.updateProfile({
      "first_name": _firstName.text.trim(),
      "last_name": _lastName.text.trim(),
      "email": _email.text.trim(),
      "course": _course.text.trim(),
      "year_level": _yearLevel,
      "contact_number": _contact.text.trim(),
      "address": _address.text.trim(),
    });
    if (!mounted) {
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(ok ? "Profile updated" : (auth.error ?? "Update failed"))),
    );
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthController>();
    final user = auth.user;
    return Scaffold(
      appBar: AppBar(
        title: const Text("Profile"),
        actions: [
          IconButton(
            onPressed: () => auth.logout(),
            icon: const Icon(Icons.logout),
            tooltip: "Log out",
          ),
        ],
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(user?.displayName ?? "", style: Theme.of(context).textTheme.titleLarge),
            Text("@${user?.username} · ${user?.role}"),
            if ((user?.profile?.studentNumber ?? "").isNotEmpty)
              Text("Student number: ${user!.profile!.studentNumber}"),
            if ((user?.profile?.employeeId ?? "").isNotEmpty)
              Text("Employee ID: ${user!.profile!.employeeId}"),
            const SizedBox(height: 16),
            TextFormField(
              controller: _firstName,
              decoration: const InputDecoration(labelText: "First name"),
              validator: (value) => value == null || value.trim().isEmpty ? "Required" : null,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _lastName,
              decoration: const InputDecoration(labelText: "Last name"),
              validator: (value) => value == null || value.trim().isEmpty ? "Required" : null,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _email,
              decoration: const InputDecoration(labelText: "Email"),
            ),
            if (user?.isStudent == true) ...[
              const SizedBox(height: 12),
              TextFormField(
                controller: _course,
                decoration: const InputDecoration(labelText: "Course"),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: _yearLevel,
                decoration: const InputDecoration(labelText: "Year level"),
                items: [
                  for (final entry in yearLevels.entries)
                    DropdownMenuItem(value: entry.key, child: Text(entry.value)),
                ],
                onChanged: (value) => setState(() => _yearLevel = value ?? _yearLevel),
              ),
            ],
            const SizedBox(height: 12),
            TextFormField(
              controller: _contact,
              decoration: const InputDecoration(labelText: "Contact number"),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _address,
              maxLines: 2,
              decoration: const InputDecoration(labelText: "Address"),
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: auth.busy ? null : _save,
              child: const Text("Save profile"),
            ),
          ],
        ),
      ),
    );
  }
}
