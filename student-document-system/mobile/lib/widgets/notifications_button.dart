import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../services/auth_controller.dart";
import "../screens/notifications_screen.dart";

/// Bell icon (upper right) with red unread badge.
class NotificationsButton extends StatefulWidget {
  const NotificationsButton({super.key, this.color});

  final Color? color;

  @override
  State<NotificationsButton> createState() => _NotificationsButtonState();
}

class _NotificationsButtonState extends State<NotificationsButton> {
  int _unread = 0;

  @override
  void initState() {
    super.initState();
    _loadUnread();
  }

  Future<void> _loadUnread() async {
    try {
      final items = await context.read<AuthController>().api.notifications();
      if (!mounted) {
        return;
      }
      setState(() => _unread = items.where((item) => !item.isRead).length);
    } catch (_) {
      // Badge stays at 0 if the API is unreachable.
    }
  }

  Future<void> _open() async {
    await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => const NotificationsScreen()),
    );
    if (mounted) {
      _loadUnread();
    }
  }

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: "Notifications",
      onPressed: _open,
      icon: Badge(
        isLabelVisible: _unread > 0,
        backgroundColor: AppTheme.danger,
        label: Text(
          _unread > 9 ? "9+" : "$_unread",
          style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.w700),
        ),
        child: Icon(Icons.notifications_outlined, color: widget.color ?? AppTheme.navy),
      ),
    );
  }
}
