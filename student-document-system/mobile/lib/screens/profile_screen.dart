import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../services/auth_controller.dart";
import "../widgets/greeting_header.dart";
import "../widgets/logout_button.dart";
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
    final profile = user?.profile;
    final initials = (user?.firstName.isNotEmpty == true ? user!.firstName[0] : (user?.username.isNotEmpty == true ? user!.username[0] : "?"))
        .toUpperCase();

    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 32),
            children: [
              const Text(
                "Profile",
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: AppTheme.text),
              ),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [AppTheme.navy, Color(0xFF1D4A36)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Row(
                  children: [
                    CircleAvatar(
                      radius: 28,
                      backgroundColor: Colors.white.withValues(alpha: 0.18),
                      child: Text(initials, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 22)),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            user?.displayName ?? "",
                            style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 18),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            user?.isStudent == true
                                ? "Student ID Card"
                                : (user?.isAdmin == true ? "Administrator" : "Records Personnel"),
                            style: TextStyle(color: Colors.white.withValues(alpha: 0.8), fontSize: 12),
                          ),
                          if ((profile?.studentNumber ?? "").isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Text(profile!.studentNumber!, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600)),
                          ],
                          if ((profile?.course ?? "").isNotEmpty || (profile?.yearLevel ?? "").isNotEmpty) ...[
                            const SizedBox(height: 4),
                            Text(
                              [
                                if ((profile?.course ?? "").isNotEmpty) profile!.course,
                                if ((profile?.yearLevel ?? "").isNotEmpty) yearLevelLabel(profile?.yearLevel),
                              ].join(" · "),
                              style: TextStyle(color: Colors.white.withValues(alpha: 0.85), fontSize: 12),
                            ),
                          ],
                          if ((profile?.employeeId ?? "").isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Text("Employee ID: ${profile!.employeeId}", style: const TextStyle(color: Colors.white)),
                          ],
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 18),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    children: [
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
                      const SizedBox(height: 18),
                      FilledButton(
                        onPressed: auth.busy ? null : _save,
                        child: const Text("Save profile"),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              FilledButton.icon(
                style: FilledButton.styleFrom(
                  backgroundColor: AppTheme.danger,
                  foregroundColor: Colors.white,
                ),
                onPressed: auth.busy ? null : () => confirmAndLogout(context),
                icon: const Icon(Icons.logout),
                label: const Text("Log out"),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
