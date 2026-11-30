import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";
import "../widgets/logout_button.dart";
import "../widgets/notifications_button.dart";
import "document_detail_screen.dart";

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key});

  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen> {
  late Future<List<DocumentType>> _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthController>().api.documentTypes();
  }

  Future<void> _reload() async {
    setState(() {
      _future = context.read<AuthController>().api.documentTypes();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Document catalog"),
        actions: const [
          NotificationsButton(),
          LogoutButton(iconOnly: true),
        ],
      ),
      body: FutureBuilder<List<DocumentType>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return EmptyState(
              icon: Icons.wifi_off,
              title: "Catalog unavailable",
              message: snapshot.error.toString(),
            );
          }
          final types = snapshot.data ?? [];
          if (types.isEmpty) {
            return const EmptyState(
              icon: Icons.description_outlined,
              title: "No document types yet",
              message: "Ask the Records Office to publish the catalog.",
            );
          }
          return RefreshIndicator(
            onRefresh: _reload,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: types.length,
              separatorBuilder: (_, _) => const SizedBox(height: 12),
              itemBuilder: (context, index) {
                final type = types[index];
                return Card(
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(16),
                    title: Text(type.name, style: const TextStyle(fontWeight: FontWeight.w600)),
                    subtitle: Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Text("${type.code} · about ${type.processingDays} working days"),
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => DocumentDetailScreen(documentType: type)),
                      );
                    },
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
