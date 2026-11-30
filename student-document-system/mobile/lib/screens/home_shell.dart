import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../services/auth_controller.dart";
import "document_picker_screen.dart";
import "home_dashboard_screen.dart";
import "notifications_screen.dart";
import "profile_screen.dart";
import "request_detail_screen.dart";
import "request_list_screen.dart";

/// Lets nested screens keep the bottom bar and jump to another tab.
class ShellNavigation {
  ShellNavigation._(this._selectTab, {required this.isStaff, required this.openNewRequest});

  final void Function(int index, {Widget? pushRoute}) _selectTab;
  final bool isStaff;
  final VoidCallback openNewRequest;

  void openHome({Widget? detail}) => _selectTab(0, pushRoute: detail);

  void openRequests({Widget? detail}) => _selectTab(0, pushRoute: detail);

  void openProfile() => _selectTab(1);

  static ShellNavigation of(BuildContext context) {
    final scope = context.dependOnInheritedWidgetOfExactType<_ShellNavigationScope>();
    assert(scope != null, "ShellNavigation is only available inside HomeShell.");
    return scope!.navigation;
  }

  static ShellNavigation? maybeOf(BuildContext context) {
    return context.dependOnInheritedWidgetOfExactType<_ShellNavigationScope>()?.navigation;
  }
}

class _ShellNavigationScope extends InheritedWidget {
  const _ShellNavigationScope({
    required this.navigation,
    required super.child,
  });

  final ShellNavigation navigation;

  @override
  bool updateShouldNotify(covariant _ShellNavigationScope oldWidget) => false;
}

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;
  late final List<GlobalKey<NavigatorState>> _navigatorKeys =
      List.generate(2, (_) => GlobalKey<NavigatorState>());

  void _selectTab(int value, {Widget? pushRoute}) {
    while (_navigatorKeys.length <= value) {
      _navigatorKeys.add(GlobalKey<NavigatorState>());
    }
    if (value == _index) {
      final nav = _navigatorKeys[value].currentState;
      nav?.popUntil((route) => route.isFirst);
      if (pushRoute != null) {
        nav?.push(MaterialPageRoute(builder: (_) => pushRoute));
      }
      return;
    }
    setState(() => _index = value);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final nav = _navigatorKeys[value].currentState;
      nav?.popUntil((route) => route.isFirst);
      if (pushRoute != null) {
        nav?.push(MaterialPageRoute(builder: (_) => pushRoute));
      }
    });
  }

  void _openNewRequest() {
    final nav = _navigatorKeys[0].currentState;
    if (_index != 0) {
      setState(() => _index = 0);
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _navigatorKeys[0].currentState?.push(
          MaterialPageRoute(builder: (_) => const DocumentPickerScreen()),
        );
      });
      return;
    }
    nav?.push(MaterialPageRoute(builder: (_) => const DocumentPickerScreen()));
  }

  Future<bool> _handleBack() async {
    final navigator = _navigatorKeys[_index].currentState;
    if (navigator != null && navigator.canPop()) {
      navigator.pop();
      return false;
    }
    return true;
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthController>().user;
    final staff = user?.isStaff == true;
    final pages = staff
        ? [
            const RequestListScreen(title: "Assigned requests", staffMode: true),
            const ProfileScreen(),
          ]
        : [
            const HomeDashboardScreen(),
            const ProfileScreen(),
          ];
    if (_index >= pages.length) {
      _index = 0;
    }
    final navigation = ShellNavigation._(
      _selectTab,
      isStaff: staff,
      openNewRequest: _openNewRequest,
    );

    return _ShellNavigationScope(
      navigation: navigation,
      child: PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, _) async {
          if (didPop) {
            return;
          }
          final shouldExit = await _handleBack();
          if (shouldExit && context.mounted) {
            Navigator.of(context, rootNavigator: true).maybePop();
          }
        },
        child: Scaffold(
          extendBody: !staff,
          body: IndexedStack(
            index: _index,
            children: [
              for (var i = 0; i < pages.length; i++)
                _TabNavigator(
                  navigatorKey: _navigatorKeys[i],
                  root: pages[i],
                ),
            ],
          ),
          floatingActionButton: staff
              ? null
              : SizedBox(
                  width: 62,
                  height: 62,
                  child: FloatingActionButton(
                    onPressed: _openNewRequest,
                    elevation: 8,
                    backgroundColor: AppTheme.crimson,
                    foregroundColor: Colors.white,
                    shape: const CircleBorder(),
                    child: const Icon(Icons.add, size: 30),
                  ),
                ),
          floatingActionButtonLocation: FloatingActionButtonLocation.centerDocked,
          bottomNavigationBar: _OfficeBottomBar(
            index: _index,
            isStaff: staff,
            onHome: () => _selectTab(0),
            onProfile: () => _selectTab(1),
          ),
        ),
      ),
    );
  }
}

class _TabNavigator extends StatelessWidget {
  const _TabNavigator({
    required this.navigatorKey,
    required this.root,
  });

  final GlobalKey<NavigatorState> navigatorKey;
  final Widget root;

  @override
  Widget build(BuildContext context) {
    return Navigator(
      key: navigatorKey,
      onGenerateRoute: (settings) {
        return MaterialPageRoute(
          settings: settings,
          builder: (_) => root,
        );
      },
    );
  }
}

class _OfficeBottomBar extends StatelessWidget {
  const _OfficeBottomBar({
    required this.index,
    required this.isStaff,
    required this.onHome,
    required this.onProfile,
  });

  final int index;
  final bool isStaff;
  final VoidCallback onHome;
  final VoidCallback onProfile;

  @override
  Widget build(BuildContext context) {
    final bar = BottomAppBar(
      color: Colors.white,
      elevation: 10,
      shadowColor: Colors.black26,
      surfaceTintColor: Colors.white,
      padding: EdgeInsets.zero,
      height: 64,
      shape: isStaff ? null : const CircularNotchedRectangle(),
      notchMargin: 8,
      child: SafeArea(
        top: false,
        child: Row(
          children: [
            Expanded(
              child: _NavItem(
                icon: Icons.home_outlined,
                activeIcon: Icons.home_rounded,
                label: "Home",
                selected: index == 0,
                onTap: onHome,
              ),
            ),
            if (!isStaff) const SizedBox(width: 72),
            Expanded(
              child: _NavItem(
                icon: Icons.person_outline,
                activeIcon: Icons.person,
                label: "Profile",
                selected: index == 1,
                onTap: onProfile,
              ),
            ),
          ],
        ),
      ),
    );
    return bar;
  }
}

class _NavItem extends StatelessWidget {
  const _NavItem({
    required this.icon,
    required this.activeIcon,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final IconData activeIcon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = selected ? AppTheme.navy : AppTheme.muted;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(12),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(selected ? activeIcon : icon, color: color),
          const SizedBox(height: 4),
          Text(label, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
        ],
      ),
    );
  }
}

/// Opens a request under Home while keeping the bottom bar.
void openRequestInShell(BuildContext context, {required int requestId, bool staffMode = false}) {
  final shell = ShellNavigation.maybeOf(context);
  if (shell == null) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => RequestDetailScreen(requestId: requestId, staffMode: staffMode),
      ),
    );
    return;
  }
  shell.openRequests(
    detail: RequestDetailScreen(requestId: requestId, staffMode: staffMode),
  );
}

void openNotifications(BuildContext context) {
  Navigator.of(context).push(
    MaterialPageRoute(builder: (_) => const NotificationsScreen()),
  );
}
