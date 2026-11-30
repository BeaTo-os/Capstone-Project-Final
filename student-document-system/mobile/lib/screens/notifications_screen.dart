import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";
import "request_detail_screen.dart";

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  late Future<List<AppNotification>> _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthController>().api.notifications();
  }

  Future<void> _reload() async {
    setState(() {
      _future = context.read<AuthController>().api.notifications();
    });
    await _future;
  }

  Future<void> _open(AppNotification item) async {
    final api = context.read<AuthController>().api;
    if (!item.isRead) {
      await api.markNotificationRead(item.id);
    }
    if (!mounted) {
      return;
    }
    final requestId = item.requestId;
    if (requestId == null) {
      await showDialog<void>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(item.title),
          content: Text(item.message),
          actions: [
            TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text("Close")),
          ],
        ),
      );
      if (mounted) {
        _reload();
      }
      return;
    }
    final staff = context.read<AuthController>().user?.isStaff == true;
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => RequestDetailScreen(requestId: requestId, staffMode: staff),
      ),
    );
    if (mounted) {
      _reload();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Notifications"),
      ),
      body: FutureBuilder<List<AppNotification>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return EmptyState(
              icon: Icons.notifications_off_outlined,
              title: "Unable to load",
              message: snapshot.error.toString(),
            );
          }
          final items = snapshot.data ?? [];
          if (items.isEmpty) {
            return const EmptyState(
              icon: Icons.notifications_none,
              title: "No notifications yet",
              message: "Status updates from the Records Office will appear here.",
            );
          }
          return RefreshIndicator(
            onRefresh: _reload,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: items.length,
              separatorBuilder: (_, _) => const Divider(),
              itemBuilder: (context, index) {
                final item = items[index];
                final when = item.createdAt == null
                    ? ""
                    : DateFormat.yMMMd().add_jm().format(item.createdAt!.toLocal());
                return ListTile(
                  leading: Icon(item.isRead ? Icons.mark_email_read_outlined : Icons.mark_email_unread),
                  title: Text(item.title),
                  subtitle: Text("${item.message}\n$when"),
                  isThreeLine: true,
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => _open(item),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
