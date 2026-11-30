import "package:material_ui/material_ui.dart";

import "../models/models.dart";
import "new_request_screen.dart";

class DocumentDetailScreen extends StatelessWidget {
  const DocumentDetailScreen({super.key, required this.documentType});

  final DocumentType documentType;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(documentType.name)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(documentType.code, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 8),
          Text(documentType.description.isEmpty ? "No description provided." : documentType.description),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text("Guidelines", style: TextStyle(fontWeight: FontWeight.w700)),
                  const SizedBox(height: 8),
                  Text(documentType.guidelines.isEmpty ? "Follow Records Office instructions." : documentType.guidelines),
                  const SizedBox(height: 8),
                  Text("Typical processing: ${documentType.processingDays} working days"),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text("Required attachments", style: TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          if (documentType.requirements.isEmpty)
            const Text("No extra files are required for this document.")
          else
            ...documentType.requirements.map(
              (item) => ListTile(
                contentPadding: EdgeInsets.zero,
                leading: Icon(item.isMandatory ? Icons.check_circle : Icons.radio_button_unchecked),
                title: Text(item.name),
                subtitle: Text(
                  "${item.description}\nAllowed: ${item.allowedExtensions} · max ${item.maxFileSizeMb} MB",
                ),
                isThreeLine: true,
              ),
            ),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: () {
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => NewRequestScreen(initialDocumentType: documentType),
                ),
              );
            },
            child: const Text("Request this document"),
          ),
        ],
      ),
    );
  }
}
