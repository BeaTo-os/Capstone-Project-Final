import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../screens/register_screen.dart";
import "../services/auth_controller.dart";
import "notifications_button.dart";

String greetingForNow([DateTime? now]) {
  final hour = (now ?? DateTime.now()).hour;
  if (hour < 12) {
    return "Good morning";
  }
  if (hour < 18) {
    return "Good afternoon";
  }
  return "Good evening";
}

String yearLevelLabel(String? key) {
  if (key == null || key.isEmpty) {
    return "";
  }
  return yearLevels[key] ?? key;
}

class GreetingHeader extends StatelessWidget {
  const GreetingHeader({super.key, this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthController>().user;
    final profile = user?.profile;
    final courseYear = [
      if ((profile?.course ?? "").trim().isNotEmpty) profile!.course!.trim(),
      if ((profile?.yearLevel ?? "").trim().isNotEmpty) yearLevelLabel(profile!.yearLevel),
    ].join(" · ");
    final studentNo = (profile?.studentNumber ?? "").trim();

    return Padding(
      padding: EdgeInsets.fromLTRB(20, compact ? 8 : 16, 12, 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  "${greetingForNow()}, ${user?.firstName.isNotEmpty == true ? user!.firstName : (user?.displayName ?? "")}!",
                  style: const TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.text,
                    height: 1.2,
                  ),
                ),
                if (studentNo.isNotEmpty || courseYear.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    [
                      if (studentNo.isNotEmpty) studentNo,
                      if (courseYear.isNotEmpty) courseYear,
                    ].join(" · "),
                    style: const TextStyle(
                      fontSize: 13,
                      color: AppTheme.muted,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ],
            ),
          ),
          const NotificationsButton(color: AppTheme.navy),
        ],
      ),
    );
  }
}
