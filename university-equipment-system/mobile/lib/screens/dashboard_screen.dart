import 'package:intl/intl.dart';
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

class _Kpi {
  const _Kpi(this.label, this.value, this.icon, this.color, [this.tab]);
  final String label;
  final String value;
  final IconData icon;
  final Color color;
  final String? tab;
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
      builder: (context, d, reload) {
        final unread = d.notifications.unreadCount ?? d.notifications.count;
        return ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: AppSpacing.cardList,
          children: [
            _GreetingHeader(user: user),
            Padding(
              padding: const EdgeInsets.fromLTRB(AppSpacing.lg, AppSpacing.md, AppSpacing.lg, AppSpacing.sm - 2),
              child: _KpiGrid(
                items: user.isStaff && d.kpis != null ? _staffKpis(d.kpis!) : _borrowerKpis(d),
                onNavigate: onNavigate,
              ),
            ),
            if (d.overdue.items.isNotEmpty) _OverdueBanner(overdue: d.overdue, onTap: () => onNavigate('borrowings')),
            if (user.isStaff && d.kpis != null) _AvailabilityCard(kpis: d.kpis!),
            SectionCard(
              title: user.isStaff ? 'Pending approvals' : 'My recent reservations',
              icon: user.isStaff ? Icons.fact_check_outlined : Icons.event_note_outlined,
              actionLabel: 'View all',
              onAction: () => onNavigate('reservations'),
              children: [
                if (d.reservations.items.isEmpty)
                  _InlineEmpty(
                    icon: Icons.event_available_outlined,
                    text: user.isStaff ? 'No reservations waiting for review.' : 'You have no reservations yet.',
                  )
                else
                  for (final r in d.reservations.items.take(4))
                    ListTile(
                      title: Text('${r.reference} · ${r.equipmentName}',
                          maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: Text(user.isStaff ? '${r.borrowerName} · ${fmtDateTime(r.start)}' : fmtDateTime(r.start)),
                      trailing: StatusChip(status: r.status, label: r.statusDisplay),
                      onTap: () async {
                        await Navigator.of(context).push<bool>(
                          MaterialPageRoute(builder: (_) => ReservationDetailScreen(reservationId: r.id)),
                        );
                        await reload();
                      },
                    ),
              ],
            ),
            SectionCard(
              title: 'Active borrowings & due dates',
              icon: Icons.swap_horiz,
              actionLabel: 'View all',
              onAction: () => onNavigate('borrowings'),
              children: [
                if (d.active.items.isEmpty)
                  const _InlineEmpty(icon: Icons.assignment_turned_in_outlined, text: 'No active borrowings.')
                else
                  for (final b in d.active.items.take(4))
                    ListTile(
                      title: Text('${b.equipmentName} × ${b.quantity}',
                          maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: Text('${user.isStaff ? '${b.borrowerName} · ' : ''}Due ${fmtDateTime(b.expectedReturnAt)}'),
                      trailing: StatusChip(status: b.status, label: b.statusDisplay),
                      onTap: () async {
                        await Navigator.of(context).push<bool>(
                          MaterialPageRoute(builder: (_) => BorrowingDetailScreen(borrowingId: b.id)),
                        );
                        await reload();
                      },
                    ),
              ],
            ),
            Card(
              child: ListTile(
                contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                leading: Container(
                  width: 40,
                  height: 40,
                  decoration: BoxDecoration(
                    color: Theme.of(context).colorScheme.primary.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Icon(Icons.notifications_none, color: Theme.of(context).colorScheme.primary),
                ),
                title: Text(unread == 0 ? 'You\'re all caught up' : '$unread unread notification(s)',
                    style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: const Text('Reminders, status updates and overdue notices'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => onNavigate('notifications'),
              ),
            ),
          ],
        );
      },
    );
  }

  List<_Kpi> _staffKpis(DashboardKpis k) => [
        _Kpi('Total equipment', '${k.count('total_equipment')}', Icons.inventory_2_outlined, AppTheme.roseInk, 'equipment'),
        _Kpi('Available', '${k.count('available_equipment')}', Icons.check_circle_outline, AppTheme.success, 'equipment'),
        _Kpi('Borrowed', '${k.count('borrowed_equipment')}', Icons.outbox_outlined, AppTheme.info, 'borrowings'),
        _Kpi('Pending requests', '${k.count('pending_reservations')}', Icons.hourglass_top, AppTheme.warning, 'reservations'),
        _Kpi('Overdue', '${k.count('overdue_transactions')}', Icons.warning_amber_rounded, AppTheme.danger, 'borrowings'),
        _Kpi('Returns today', '${k.count('returns_today')}', Icons.assignment_return_outlined, AppTheme.success, 'borrowings'),
        _Kpi('Active borrowings', '${k.count('active_borrowings')}', Icons.swap_horiz, AppTheme.roseInk, 'borrowings'),
        _Kpi('Maintenance', '${k.count('under_maintenance')}', Icons.build_outlined, AppTheme.maintenance, 'equipment'),
        _Kpi('Utilization', '${k.utilization.toStringAsFixed(1)}%', Icons.speed, AppTheme.info),
      ];

  List<_Kpi> _borrowerKpis(_DashboardData d) => [
        _Kpi('Reservations', '${d.reservations.count}', Icons.event_note_outlined, AppTheme.roseInk, 'reservations'),
        _Kpi('Borrowed now', '${d.active.count + d.overdue.count}', Icons.outbox_outlined, AppTheme.info, 'borrowings'),
        _Kpi('Overdue', '${d.overdue.count}', Icons.warning_amber_rounded, AppTheme.danger, 'borrowings'),
      ];
}

class _GreetingHeader extends StatelessWidget {
  const _GreetingHeader({required this.user});
  final AppUser user;

  @override
  Widget build(BuildContext context) {
    final name = user.firstName.isEmpty ? user.fullName : user.firstName;
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: AppSpacing.lg),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(AppTheme.radius + 4),
        color: Theme.of(context).colorScheme.primaryContainer,
        border: Border.all(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(DateFormat('EEEE, MMM d').format(DateTime.now()).toUpperCase(),
                    style: TextStyle(
                        color: AppTheme.mutedOf(context), fontSize: 12, fontWeight: FontWeight.w700, letterSpacing: 0.8)),
                const SizedBox(height: 6),
                Text('Hello, $name!', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontSize: 24)),
                const SizedBox(height: 4),
                Text(user.isStaff ? '${user.roleDisplay} dashboard' : 'Borrower dashboard',
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppTheme.mutedOf(context))),
              ],
            ),
          ),
          Container(
            width: 52,
            height: 52,
            decoration: BoxDecoration(
              color: AppTheme.primary,
              borderRadius: BorderRadius.circular(14),
            ),
            child: Icon(user.isStaff ? Icons.admin_panel_settings_outlined : Icons.school_outlined,
                color: AppTheme.onPrimaryFill, size: 28),
          ),
        ],
      ),
    );
  }
}

class _KpiGrid extends StatelessWidget {
  const _KpiGrid({required this.items, required this.onNavigate});
  final List<_Kpi> items;
  final void Function(String tab) onNavigate;

  @override
  Widget build(BuildContext context) => LayoutBuilder(builder: (context, c) {
        final cols = c.maxWidth >= 600 ? 4 : 3;
        final rows = <Widget>[];
        for (var i = 0; i < items.length; i += cols) {
          final slice = items.skip(i).take(cols).toList();
          rows.add(IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                for (var j = 0; j < cols; j++) ...[
                  if (j > 0) const SizedBox(width: 8),
                  Expanded(
                    child: j < slice.length
                        ? KpiTile(
                            label: slice[j].label,
                            value: slice[j].value,
                            icon: slice[j].icon,
                            color: slice[j].color,
                            onTap: slice[j].tab == null ? null : () => onNavigate(slice[j].tab!),
                          )
                        : const SizedBox.shrink(),
                  ),
                ],
              ],
            ),
          ));
          if (i + cols < items.length) rows.add(const SizedBox(height: 8));
        }
        return Column(children: rows);
      });
}

class _OverdueBanner extends StatelessWidget {
  const _OverdueBanner({required this.overdue, required this.onTap});
  final PageResult<Borrowing> overdue;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final danger = AppTheme.tone(context, AppTheme.danger);
    return Card(
      color: Color.alphaBlend(danger.withValues(alpha: 0.07), Theme.of(context).colorScheme.surface),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppTheme.radius),
        side: BorderSide(color: danger.withValues(alpha: 0.3)),
      ),
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
        leading: Icon(Icons.warning_amber_rounded, color: danger, size: AppIcon.lg),
        title: Text('${overdue.count} overdue item(s)', style: TextStyle(fontWeight: FontWeight.w700, color: danger)),
        subtitle: Text(overdue.items.take(2).map((b) => '${b.equipmentName} (${b.overdueDays}d)').join(' · ')),
        trailing: Icon(Icons.chevron_right, color: danger),
        onTap: onTap,
      ),
    );
  }
}

/// Stacked bar of how the inventory is split right now. Uses only live KPI counts from the API.
class _AvailabilityCard extends StatelessWidget {
  const _AvailabilityCard({required this.kpis});
  final DashboardKpis kpis;

  @override
  Widget build(BuildContext context) {
    final total = kpis.count('total_equipment');
    if (total <= 0) return const SizedBox.shrink();
    final available = kpis.count('available_equipment');
    final borrowed = kpis.count('borrowed_equipment');
    final maintenance = kpis.count('under_maintenance');
    final other = (total - available - borrowed - maintenance).clamp(0, total);
    final parts = <(String, int, Color)>[
      ('Available', available, AppTheme.success),
      ('In use', borrowed, AppTheme.roseInk),
      ('Maintenance', maintenance, AppTheme.maintenance),
      if (other > 0) ('Other', other, AppTheme.muted),
    ];
    final theme = Theme.of(context);
    return SectionCard(
      title: 'Equipment availability',
      icon: Icons.donut_small_outlined,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: Semantics(
            label: parts.map((p) => '${p.$1} ${p.$2}').join(', '),
            excludeSemantics: true,
            child: ClipRRect(
              borderRadius: BorderRadius.circular(999),
              child: SizedBox(
                height: 10,
                child: Row(
                  children: [
                    for (final p in parts)
                      if (p.$2 > 0)
                        Expanded(
                          flex: p.$2,
                          child: Container(
                            margin: const EdgeInsets.only(right: 2),
                            color: AppTheme.tone(context, p.$3),
                          ),
                        ),
                  ],
                ),
              ),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
          child: Wrap(
            spacing: 16,
            runSpacing: 6,
            children: [
              for (final p in parts)
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      width: 8,
                      height: 8,
                      decoration: BoxDecoration(color: AppTheme.tone(context, p.$3), shape: BoxShape.circle),
                    ),
                    const SizedBox(width: 6),
                    Text('${p.$1} · ${p.$2}',
                        style: theme.textTheme.bodySmall?.copyWith(fontWeight: FontWeight.w600)),
                  ],
                ),
            ],
          ),
        ),
      ],
    );
  }
}

class _InlineEmpty extends StatelessWidget {
  const _InlineEmpty({required this.icon, required this.text});
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 14),
        child: Row(
          children: [
            Icon(icon, size: 20, color: AppTheme.mutedOf(context)),
            const SizedBox(width: 10),
            Expanded(child: Text(text, style: TextStyle(color: AppTheme.mutedOf(context)))),
          ],
        ),
      );
}
