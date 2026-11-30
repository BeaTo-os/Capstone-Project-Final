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
        itemBuilder: (context, n) {
          final scheme = Theme.of(context).colorScheme;
          final muted = AppTheme.mutedOf(context);
          return Card(
          color: n.isRead ? scheme.surface : scheme.primaryContainer,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppTheme.radius),
            side: BorderSide(color: n.isRead ? scheme.outlineVariant : scheme.primary.withValues(alpha: 0.3)),
          ),
          child: ListTile(
            contentPadding: const EdgeInsets.fromLTRB(16, 8, 8, 8),
            leading: Container(
              width: 40,
              height: 40,
              decoration: BoxDecoration(
                color: (n.isRead ? muted : scheme.primary).withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(_icon(n.type), color: n.isRead ? muted : scheme.primary, size: 22),
            ),
            title: Text(n.title, style: TextStyle(fontWeight: n.isRead ? FontWeight.w500 : FontWeight.w700)),
            subtitle: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const SizedBox(height: 2),
                Text(n.message),
                const SizedBox(height: 4),
                Text(
                  n.isRead ? fmtDateTime(n.createdAt) : 'Unread · ${fmtDateTime(n.createdAt)}',
                  style: TextStyle(fontSize: 12, color: muted),
                ),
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
        );
        },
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
      padding: AppSpacing.cardList,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 60,
                      height: 60,
                      alignment: Alignment.center,
                      decoration: const BoxDecoration(
                        shape: BoxShape.circle,
                        color: AppTheme.primary,
                      ),
                      child: Text(
                        u.fullName.trim().isEmpty
                            ? '?'
                            : u.fullName.trim().split(RegExp(r'\s+')).map((p) => p[0]).take(2).join().toUpperCase(),
                        style: const TextStyle(color: AppTheme.onPrimaryFill, fontSize: 22, fontWeight: FontWeight.w700),
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(u.fullName, style: Theme.of(context).textTheme.titleLarge),
                          const SizedBox(height: 4),
                          StatusChip(status: 'ACTIVE', label: u.roleDisplay),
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
                  Row(children: [
                    Icon(Icons.lock_outline, size: 20, color: Theme.of(context).colorScheme.primary),
                    const SizedBox(width: 8),
                    Text('Change password', style: Theme.of(context).textTheme.titleMedium),
                  ]),
                  const SizedBox(height: 14),
                  TextFormField(
                    controller: _current,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Current password'),
                    validator: (v) => Validators.required(v, 'Current password'),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  TextFormField(
                    controller: _next,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'New password (min. 8 characters)'),
                    validator: (v) => Validators.minLength(v, 8, 'New password'),
                  ),
                  const SizedBox(height: AppSpacing.md),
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
          padding: const EdgeInsets.all(AppSpacing.lg),
          child: OutlinedButton.icon(
            key: const Key('logout_button'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppTheme.danger,
              minimumSize: const Size.fromHeight(48),
              side: BorderSide(color: AppTheme.danger.withValues(alpha: 0.5)),
            ),
            onPressed: () async {
              final ok = await confirmDialog(
                context,
                title: 'Sign out?',
                message: 'You will need to sign in again to continue.',
                confirmLabel: 'Sign out',
              );
              if (ok) await auth.logout();
            },
            icon: const Icon(Icons.logout),
            label: const Text('Sign Out'),
          ),
        ),
      ],
    );
  }
}
