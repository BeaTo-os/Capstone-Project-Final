import "package:file_picker/file_picker.dart";
import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/api_client.dart";
import "../services/auth_controller.dart";
import "request_detail_screen.dart";

class AttachmentsScreen extends StatefulWidget {
  const AttachmentsScreen({
    super.key,
    required this.request,
    required this.documentType,
  });

  final DocumentRequest request;
  final DocumentType documentType;

  @override
  State<AttachmentsScreen> createState() => _AttachmentsScreenState();
}

class _AttachmentsScreenState extends State<AttachmentsScreen> {
  final _uploaded = <int, String>{};
  bool _busy = false;
  String? _error;

  Future<void> _pick(DocumentRequirement requirement) async {
    final api = context.read<AuthController>().api;
    final result = await FilePicker.platform.pickFiles(
      withData: true,
      type: FileType.custom,
      allowedExtensions: requirement.allowedExtensions
          .split(",")
          .map((item) => item.trim().replaceAll(".", ""))
          .where((item) => item.isNotEmpty)
          .toList(),
    );
    if (result == null || result.files.isEmpty) {
      return;
    }
    final file = result.files.single;
    if (file.path == null && file.bytes == null) {
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await api.uploadAttachment(
        requestId: widget.request.id,
        requirementId: requirement.id,
        filePath: file.path,
        fileBytes: file.bytes,
        fileName: file.name,
      );
      setState(() => _uploaded[requirement.id] = file.name);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  void _openDetail() {
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => RequestDetailScreen(requestId: widget.request.id)),
    );
  }

  @override
  Widget build(BuildContext context) {
    final requirements = widget.documentType.requirements;
    return Scaffold(
      appBar: AppBar(title: const Text("Upload attachments")),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text("Request ${widget.request.requestNumber}", style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          const Text("Upload the files listed below. Mandatory files should be attached before the office verifies your request."),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: const TextStyle(color: Colors.red)),
          ],
          const SizedBox(height: 16),
          if (requirements.isEmpty)
            const Text("No attachments are required. You can go to tracking now.")
          else
            ...requirements.map((item) {
              final uploaded = _uploaded[item.id];
              return Card(
                child: ListTile(
                  title: Text(item.name),
                  subtitle: Text(uploaded == null ? item.description : "Uploaded: $uploaded"),
                  trailing: FilledButton.tonal(
                    onPressed: _busy ? null : () => _pick(item),
                    child: Text(uploaded == null ? "Upload" : "Replace"),
                  ),
                ),
              );
            }),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: _busy ? null : _openDetail,
            child: const Text("Continue to tracking"),
          ),
        ],
      ),
    );
  }
}
