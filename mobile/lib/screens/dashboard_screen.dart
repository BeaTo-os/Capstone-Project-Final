import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
import '../models/models.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../widgets/common.dart';
import 'borrowing_screens.dart';
import 'reservation_screens.dart';

class _DashboardData {
  final PageResult<Reservation> reservations;
  final PageResult<Borrowing> active;
  final PageResult<Borrowing> overdue;
  final PageResult<AppNotification> notifications;
  final DashboardKpis? kpis;
  _DashboardData(this.reservations, this.active, this.overdue, this.notifications, this.kpis);
}

/// Role-aware home dashboard with live data from the API.
class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key, required this.onNavigate});

  /// Switches the surrounding bottom navigation tab.
  final void Function(String tab) onNavigate;

  Future<_DashboardData> _load(ApiClient api, AppUser user) async {
    final res = await api.reservations(status: user.isStaff ? 'PENDING' : '');
    final active = await api.borrowings(status: 'ACTIVE');
    final overdue = await api.borrowings(status: 'OVERDUE');
    final notes = await api.notifications(unreadOnly: true);
    final kpis = user.isStaff ? await api.dashboardKpis() : null;
    return _DashboardData(res, active, overdue, notes, kpis);
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    final user = context.watch<AuthProvider>().user!;
    return AsyncBody<_DashboardData>(
      loader: () => _load(api, user),
      builder: (context, d, reload) => ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(12),
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(4, 4, 4, 12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Hello, ${user.firstName.isEmpty ? user.fullName : user.firstName}!',
                    style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
                Text(user.isStaff ? '${user.roleDisplay} dashboard' : 'Borrower dashboard',
                    style: const TextStyle(color: Colors.grey)),
              ],
            ),
          ),
          if (user.isStaff && d.kpis != null) _staffKpis(d.kpis!) else _borrowerKpis(d),
          if (d.overdue.items.isNotEmpty)
            Card(
              color: AppTheme.danger.withValues(alpha: 0.08),
              child: ListTile(
                leading: const Icon(Icons.warning_amber, color: AppTheme.danger),
                title: Text('${d.overdue.count} overdue item(s)',
                    style: const TextStyle(fontWeight: FontWeight.bold, color: AppTheme.danger)),
                subtitle: Text(d.overdue.items.take(2).map((b) => '${b.equipmentName} (${b.overdueDays}d)').join(' · ')),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => onNavigate('borrowings'),
              ),
            ),
          _section(
            context,
            user.isStaff ? 'Pending approvals' : 'My recent reservations',
            d.reservations.items.take(4).toList(),
            (r) => ListTile(
              title: Text('${r.reference} · ${r.equipmentName}'),
              subtitle: Text(user.isStaff ? '${r.borrowerName} · ${fmtDateTime(r.start)}' : fmtDateTime(r.start)),
              trailing: StatusChip(status: r.status, label: r.statusDisplay),
              onTap: () async {
                await Navigator.of(context).push<bool>(
                  MaterialPageRoute(builder: (_) => ReservationDetailScreen(reservationId: r.id)),
                );
                await reload();
              },
            ),
            emptyText: user.isStaff ? 'No reservations waiting for review.' : 'You have no reservations yet.',
            actionLabel: 'View all',
            onAction: () => onNavigate('reservations'),
          ),
          _section(
            context,
            'Active borrowings & due dates',
            d.active.items.take(4).toList(),
            (b) => ListTile(
              title: Text('${b.equipmentName} × ${b.quantity}'),
              subtitle: Text(
                  '${user.isStaff ? '${b.borrowerName} · ' : ''}Due ${fmtDateTime(b.expectedReturnAt)}'),
              trailing: StatusChip(status: b.status, label: b.statusDisplay),
              onTap: () async {
                await Navigator.of(context).push<bool>(
                  MaterialPageRoute(builder: (_) => BorrowingDetailScreen(borrowingId: b.id)),
                );
                await reload();
              },
            ),
            emptyText: 'No active borrowings.',
            actionLabel: 'View all',
            onAction: () => onNavigate('borrowings'),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.notifications_none, color: AppTheme.primary),
              title: Text('${d.notifications.unreadCount ?? d.notifications.count} unread notification(s)'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => onNavigate('notifications'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _kpi(String label, String value, IconData icon, Color color) => Expanded(
        child: Card(
          margin: const EdgeInsets.all(4),
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 10),
            child: Column(
              children: [
                Icon(icon, color: color),
                const SizedBox(height: 6),
                Text(value, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
                Text(label, textAlign: TextAlign.center, style: const TextStyle(fontSize: 11, color: Colors.grey)),
              ],
            ),
          ),
        ),
      );

  Widget _staffKpis(DashboardKpis k) => Column(
        children: [
          Row(children: [
            _kpi('Total equipment', '${k.count('total_equipment')}', Icons.inventory_2_outlined, AppTheme.primary),
            _kpi('Available', '${k.count('available_equipment')}', Icons.check_circle_outline, AppTheme.success),
            _kpi('Borrowed', '${k.count('borrowed_equipment')}', Icons.outbox, AppTheme.info),
          ]),
          Row(children: [
            _kpi('Pending requests', '${k.count('pending_reservations')}', Icons.hourglass_top, AppTheme.warning),
            _kpi('Overdue', '${k.count('overdue_transactions')}', Icons.warning_amber, AppTheme.danger),
            _kpi('Returns today', '${k.count('returns_today')}', Icons.assignment_return, AppTheme.success),
          ]),
          Row(children: [
            _kpi('Active borrowings', '${k.count('active_borrowings')}', Icons.swap_horiz, AppTheme.primary),
            _kpi('Maintenance', '${k.count('under_maintenance')}', Icons.build_outlined, Colors.deepPurple),
            _kpi('Utilization', '${k.utilization.toStringAsFixed(1)}%', Icons.speed, AppTheme.info),
          ]),
        ],
      );

  Widget _borrowerKpis(_DashboardData d) => Row(children: [
        _kpi('Reservations', '${d.reservations.count}', Icons.event_note, AppTheme.primary),
        _kpi('Borrowed now', '${d.active.count + d.overdue.count}', Icons.outbox, AppTheme.info),
        _kpi('Overdue', '${d.overdue.count}', Icons.warning_amber, AppTheme.danger),
      ]);

  Widget _section<T>(
    BuildContext context,
    String title,
    List<T> items,
    Widget Function(T) tile, {
    required String emptyText,
    required String actionLabel,
    required VoidCallback onAction,
  }) =>
      Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 8, 0),
                child: Row(
                  children: [
                    Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.bold))),
                    TextButton(onPressed: onAction, child: Text(actionLabel)),
                  ],
                ),
              ),
              if (items.isEmpty)
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
                  child: Text(emptyText, style: const TextStyle(color: Colors.grey)),
                )
              else
                for (final i in items) tile(i),
            ],
          ),
        ),
      );
}
