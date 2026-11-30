import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import 'borrowing_screens.dart';
import 'dashboard_screen.dart';
import 'equipment_catalog_screen.dart';
import 'notifications_profile_screens.dart';
import 'reservation_screens.dart';
import 'scanner_screen.dart';
import '../widgets/common.dart';

class _Tab {
  const _Tab(this.key, this.label, this.icon, this.selectedIcon);
  final String key;
  final String label;
  final IconData icon;
  final IconData selectedIcon;
}

/// Role-based navigation shell (borrower vs. custodian/administrator).
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;
  int _unread = 0;

  static const _borrowerTabs = [
    _Tab('home', 'Home', Icons.home_outlined, Icons.home_rounded),
    _Tab('equipment', 'Equipment', Icons.inventory_2_outlined, Icons.inventory_2),
    _Tab('reservations', 'Reservations', Icons.event_note_outlined, Icons.event_note),
    _Tab('borrowings', 'Borrowings', Icons.swap_horiz, Icons.swap_horizontal_circle),
    _Tab('profile', 'Profile', Icons.person_outline, Icons.person),
  ];

  static const _staffTabs = [
    _Tab('home', 'Dashboard', Icons.space_dashboard_outlined, Icons.space_dashboard),
    _Tab('equipment', 'Equipment', Icons.inventory_2_outlined, Icons.inventory_2),
    _Tab('reservations', 'Approvals', Icons.fact_check_outlined, Icons.fact_check),
    _Tab('borrowings', 'Borrowings', Icons.swap_horiz, Icons.swap_horizontal_circle),
    _Tab('profile', 'Profile', Icons.person_outline, Icons.person),
  ];

  @override
  void initState() {
    super.initState();
    _refreshUnread();
  }

  Future<void> _refreshUnread() async {
    try {
      final p = await context.read<ApiClient>().notifications(unreadOnly: true);
      if (mounted) setState(() => _unread = p.unreadCount ?? p.count);
    } catch (_) {
      // Badge is best-effort only.
    }
  }

  Widget _body(String key, bool staff) {
    switch (key) {
      case 'home':
        return DashboardScreen(onNavigate: _go);
      case 'equipment':
        return const EquipmentCatalogScreen();
      case 'reservations':
        return ReservationsScreen(initialStatus: staff ? 'PENDING' : '');
      case 'borrowings':
        return const BorrowingsScreen();
      default:
        return const ProfileScreen();
    }
  }

  void _go(String key) {
    if (key == 'notifications') {
      _openNotifications();
      return;
    }
    final tabs = context.read<AuthProvider>().user!.isStaff ? _staffTabs : _borrowerTabs;
    final i = tabs.indexWhere((t) => t.key == key);
    if (i >= 0) setState(() => _index = i);
  }

  Future<void> _openNotifications() async {
    await Navigator.of(context).push<void>(MaterialPageRoute(builder: (_) => const NotificationsScreen()));
    _refreshUnread();
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthProvider>().user!;
    final tabs = user.isStaff ? _staffTabs : _borrowerTabs;
    final tab = tabs[_index];
    return Scaffold(
      appBar: AppBar(
        title: tab.key == 'home'
            ? Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const BrandMark(size: 32),
                  const SizedBox(width: 10),
                  Flexible(
                    child: Text('UniEquip',
                        maxLines: 1, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleLarge),
                  ),
                ],
              )
            : Text(tab.label),
        actions: [
          IconButton(
            tooltip: 'Scan QR code',
            icon: const Icon(Icons.qr_code_scanner),
            onPressed: () => Navigator.of(context).push<void>(
              MaterialPageRoute(builder: (_) => const ScannerScreen()),
            ),
          ),
          IconButton(
            tooltip: _unread > 0 ? 'Notifications, $_unread unread' : 'Notifications',
            onPressed: _openNotifications,
            icon: Badge(
              isLabelVisible: _unread > 0,
              label: Text(_unread > 99 ? '99+' : '$_unread'),
              child: const Icon(Icons.notifications_none),
            ),
          ),
          const SizedBox(width: 4),
        ],
      ),
      body: KeyedSubtree(key: ValueKey('${user.id}-${tab.key}'), child: _body(tab.key, user.isStaff)),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) {
          setState(() => _index = i);
          _refreshUnread();
        },
        destinations: [
          for (final t in tabs)
            NavigationDestination(icon: Icon(t.icon), selectedIcon: Icon(t.selectedIcon), label: t.label),
        ],
      ),
    );
  }
}
