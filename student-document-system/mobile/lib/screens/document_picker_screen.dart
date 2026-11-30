import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/document_type_card.dart";
import "../widgets/empty_state.dart";
import "new_request_screen.dart";

/// First step after tapping +: pick a document type using Quick Request-style cards.
class DocumentPickerScreen extends StatefulWidget {
  const DocumentPickerScreen({super.key});

  @override
  State<DocumentPickerScreen> createState() => _DocumentPickerScreenState();
}

class _DocumentPickerScreenState extends State<DocumentPickerScreen> {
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

  void _openForm(DocumentType type) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => NewRequestScreen(initialDocumentType: type),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text("New request"),
        backgroundColor: AppTheme.background,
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
              title: "No document types",
              message: "Ask the Records Office to publish the catalog.",
            );
          }
          return RefreshIndicator(
            onRefresh: _reload,
            child: ListView.separated(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              itemCount: types.length + 1,
              separatorBuilder: (_, _) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                if (index == 0) {
                  return const Padding(
                    padding: EdgeInsets.only(bottom: 4),
                    child: Text(
                      "Choose a document type",
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 16,
                        color: AppTheme.text,
                      ),
                    ),
                  );
                }
                final type = types[index - 1];
                return DocumentTypeCard(
                  type: type,
                  index: index - 1,
                  onTap: () => _openForm(type),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
