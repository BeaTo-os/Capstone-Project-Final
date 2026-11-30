import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/api_client.dart";
import "../services/auth_controller.dart";
import "attachments_screen.dart";

class NewRequestScreen extends StatefulWidget {
  const NewRequestScreen({super.key, required this.documentType});

  final DocumentType documentType;

  @override
  State<NewRequestScreen> createState() => _NewRequestScreenState();
}

class _NewRequestScreenState extends State<NewRequestScreen> {
  final _formKey = GlobalKey<FormState>();
  final _purpose = TextEditingController();
  int _copies = 1;
  bool _busy = false;

  @override
  void dispose() {
    _purpose.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }
    setState(() => _busy = true);
    try {
      final api = context.read<AuthController>().api;
      final created = await api.createRequest(
        documentTypeId: widget.documentType.id,
        copies: _copies,
        purpose: _purpose.text.trim(),
      );
      if (!mounted) {
        return;
      }
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(
          builder: (_) => AttachmentsScreen(
            request: created,
            documentType: widget.documentType,
          ),
        ),
      );
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("New request")),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(widget.documentType.name, style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            Text("A unique request number will be assigned after you submit."),
            const SizedBox(height: 16),
            DropdownButtonFormField<int>(
              initialValue: _copies,
              decoration: const InputDecoration(labelText: "Number of copies"),
              items: [
                for (var i = 1; i <= 5; i++) DropdownMenuItem(value: i, child: Text("$i")),
              ],
              onChanged: (value) => setState(() => _copies = value ?? 1),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _purpose,
              maxLines: 4,
              decoration: const InputDecoration(
                labelText: "Purpose",
                hintText: "Scholarship, employment, board exam, transfer...",
              ),
              validator: (value) => value == null || value.trim().isEmpty ? "Please state the purpose." : null,
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: _busy ? null : _submit,
              child: _busy
                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Text("Submit request"),
            ),
          ],
        ),
      ),
    );
  }
}
