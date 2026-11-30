import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../services/auth_controller.dart";
import "catalog_screen.dart";
import "notifications_screen.dart";
import "profile_screen.dart";
import "request_list_screen.dart";

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthController>().user;
    final staff = user?.isStaff == true;
    final pages = staff
        ? const [
            RequestListScreen(title: "Request queue", staffMode: true),
            NotificationsScreen(),
            ProfileScreen(),
          ]
        : const [
            CatalogScreen(),
            RequestListScreen(),
            NotificationsScreen(),
            ProfileScreen(),
          ];
    final destinations = staff
        ? const [
            NavigationDestination(icon: Icon(Icons.assignment_outlined), label: "Queue"),
            NavigationDestination(icon: Icon(Icons.notifications_outlined), label: "Alerts"),
            NavigationDestination(icon: Icon(Icons.person_outline), label: "Profile"),
          ]
        : const [
            NavigationDestination(icon: Icon(Icons.menu_book_outlined), label: "Catalog"),
            NavigationDestination(icon: Icon(Icons.folder_outlined), label: "Requests"),
            NavigationDestination(icon: Icon(Icons.notifications_outlined), label: "Alerts"),
            NavigationDestination(icon: Icon(Icons.person_outline), label: "Profile"),
          ];
    if (_index >= pages.length) {
      _index = 0;
    }
    return Scaffold(
      body: IndexedStack(index: _index, children: pages),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        destinations: destinations,
        onDestinationSelected: (value) => setState(() => _index = value),
      ),
    );
  }
}
