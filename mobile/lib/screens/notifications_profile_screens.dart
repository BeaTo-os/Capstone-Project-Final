import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
import '../models/models.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../widgets/common.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  final _key = GlobalKey<PagedListState<AppNotification>>();
  bool _unreadOnly = false;

  IconData _icon(String type) {
    switch (type) {
      case 'RESERVATION_APPROVED':
      case 'READY_FOR_ISSUANCE':
        return Icons.check_circle_outline;
      case 'RESERVATION_REJECTED':
      case 'RESERVATION_CANCELLED':
        return Icons.cancel_outlined;
      case 'EQUIPMENT_ISSUED':
        return Icons.outbox;
      case 'EQUIPMENT_RETURNED':
        return Icons.assignment_return;
      case 'OVERDUE_NOTICE':
        return Icons.warning_amber;
      case 'RETURN_REMINDER':
        return Icons.alarm;
      default:
        return Icons.notifications_none;
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('Notifications'),
        actions: [
          IconButton(
            tooltip: _unreadOnly ? 'Show all' : 'Unread only',
            icon: Icon(_unreadOnly ? Icons.mark_email_unread : Icons.filter_list),
            onPressed: () {
              setState(() => _unreadOnly = !_unreadOnly);
              WidgetsBinding.instance.addPostFrameCallback((_) => _key.currentState?.refresh());
            },
          ),
          IconButton(
            tooltip: 'Mark all as read',
            icon: const Icon(Icons.done_all),
            onPressed: () async {
              try {
                await api.markAllNotificationsRead();
                _key.currentState?.refresh();
              } on ApiException catch (e) {
                if (context.mounted) showSnack(context, e.message, error: true);
              }
            },
          ),
        ],
      ),
      body: PagedList<AppNotification>(
        key: _key,
        emptyMessage: _unreadOnly ? 'You have no unread notifications.' : 'No notifications yet.',
        emptyIcon: Icons.notifications_off_outlined,
        loader: (page) => api.notifications(unreadOnly: _unreadOnly, page: page),
        itemBuilder: (context, n) => Card(
          color: n.isRead ? Colors.white : const Color(0xFFEAF2FF),
          child: ListTile(
            leading: Icon(_icon(n.type), color: n.isRead ? Colors.grey : AppTheme.primary),
            title: Text(n.title, style: TextStyle(fontWeight: n.isRead ? FontWeight.normal : FontWeight.bold)),
            subtitle: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(n.message),
                const SizedBox(height: 4),
                Text(fmtDateTime(n.createdAt), style: const TextStyle(fontSize: 11, color: Colors.grey)),
              ],
            ),
            trailing: n.isRead
                ? null
                : IconButton(
                    tooltip: 'Mark as read',
                    icon: const Icon(Icons.check),
                    onPressed: () async {
                      try {
                        await api.markNotificationRead(n.id);
                        _key.currentState?.refresh();
                      } on ApiException catch (e) {
                        if (context.mounted) showSnack(context, e.message, error: true);
                      }
                    },
                  ),
          ),
        ),
      ),
    );
  }
}

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _pwKey = GlobalKey<FormState>();
  final _current = TextEditingController();
  final _next = TextEditingController();
  final _confirm = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _current.dispose();
    _next.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _changePassword() async {
    if (!_pwKey.currentState!.validate()) return;
    setState(() => _busy = true);
    try {
      await context.read<ApiClient>().changePassword(_current.text, _next.text);
      if (!mounted) return;
      _current.clear();
      _next.clear();
      _confirm.clear();
      showSnack(context, 'Password updated successfully.');
    } on ApiException catch (e) {
      if (mounted) showSnack(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final u = auth.user!;
    return ListView(
      padding: const EdgeInsets.all(12),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    CircleAvatar(
                      radius: 28,
                      backgroundColor: AppTheme.primary,
                      child: Text(
                        u.fullName.isEmpty ? '?' : u.fullName.trim().split(' ').map((p) => p[0]).take(2).join().toUpperCase(),
                        style: const TextStyle(color: Colors.white, fontSize: 20),
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(u.fullName, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                          Text(u.roleDisplay, style: const TextStyle(color: AppTheme.primary)),
                        ],
                      ),
                    ),
                  ],
                ),
                const Divider(height: 28),
                InfoRow('Username', u.username),
                InfoRow('Email', u.email),
                InfoRow('University ID', u.universityId),
                InfoRow('Department', u.department),
                InfoRow('Phone', u.phone),
              ],
            ),
          ),
        ),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Form(
              key: _pwKey,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('Change password', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 12),
                  TextFormField(
                    controller: _current,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Current password'),
                    validator: (v) => Validators.required(v, 'Current password'),
                  ),
                  const SizedBox(height: 10),
                  TextFormField(
                    controller: _next,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'New password (min. 8 characters)'),
                    validator: (v) => Validators.minLength(v, 8, 'New password'),
                  ),
                  const SizedBox(height: 10),
                  TextFormField(
                    controller: _confirm,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Confirm new password'),
                    validator: (v) => v != _next.text ? 'Passwords do not match' : null,
                  ),
                  const SizedBox(height: 14),
                  FilledButton(
                    onPressed: _busy ? null : _changePassword,
                    child: const Text('Update Password'),
                  ),
                ],
              ),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: OutlinedButton.icon(
            key: const Key('logout_button'),
            style: OutlinedButton.styleFrom(foregroundColor: AppTheme.danger, minimumSize: const Size.fromHeight(48)),
            onPressed: () async {
              final ok = await showDialog<bool>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Sign out?'),
                  content: const Text('You will need to sign in again to continue.'),
                  actions: [
                    TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
                    FilledButton(
                      style: FilledButton.styleFrom(minimumSize: const Size(100, 44)),
                      onPressed: () => Navigator.pop(ctx, true),
                      child: const Text('Sign out'),
                    ),
                  ],
                ),
              );
              if (ok == true) await auth.logout();
            },
            icon: const Icon(Icons.logout),
            label: const Text('Sign Out'),
          ),
        ),
      ],
    );
  }
}
