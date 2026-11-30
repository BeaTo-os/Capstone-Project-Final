import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../models/models.dart";
import "../services/api_client.dart";
import "../services/attachment_picker.dart";
import "../services/auth_controller.dart";
import "home_shell.dart";
import "request_detail_screen.dart";

/// Request form after picking a document type from DocumentPickerScreen.
class NewRequestScreen extends StatefulWidget {
  const NewRequestScreen({super.key, required this.initialDocumentType});

  final DocumentType initialDocumentType;

  @override
  State<NewRequestScreen> createState() => _NewRequestScreenState();
}

class _NewRequestScreenState extends State<NewRequestScreen> {
  final _purpose = TextEditingController();
  DocumentType? _selected;
  int _copies = 1;
  bool _loadingTypes = true;
  bool _busy = false;
  String? _error;
  final Map<int, PickedAttachment> _requiredFiles = {};
  final List<PickedAttachment> _optionalFiles = [];

  @override
  void initState() {
    super.initState();
    _loadTypes();
  }

  @override
  void dispose() {
    _purpose.dispose();
    super.dispose();
  }

  Future<void> _loadTypes() async {
    try {
      final types = await context.read<AuthController>().api.documentTypes();
      if (!mounted) {
        return;
      }
      DocumentType selected = widget.initialDocumentType;
      for (final type in types) {
        if (type.id == widget.initialDocumentType.id) {
          selected = type;
          break;
        }
      }
      setState(() {
        _selected = selected;
        _loadingTypes = false;
      });
    } catch (error) {
      if (!mounted) {
        return;
      }
      setState(() {
        _loadingTypes = false;
        _error = error.toString();
      });
    }
  }

  List<DocumentRequirement> get _requirements => _selected?.requirements ?? const [];

  List<DocumentRequirement> get _mandatory => _requirements.where((item) => item.isMandatory).toList();

  int get _requiredSelected => _mandatory.where((item) => _requiredFiles.containsKey(item.id)).length;

  bool get _canSubmit {
    if (_busy || _selected == null) {
      return false;
    }
    if (_purpose.text.trim().isEmpty) {
      return false;
    }
    return _requiredSelected >= _mandatory.length;
  }

  Future<void> _pickRequired(DocumentRequirement requirement) async {
    final extensions = requirement.allowedExtensions
        .split(",")
        .map((item) => item.trim().replaceAll(".", "").toLowerCase())
        .where((item) => item.isNotEmpty)
        .toList();
    try {
      final picked = await pickAttachmentFile(extensions: extensions);
      if (picked == null || !mounted) {
        return;
      }
      final maxBytes = requirement.maxFileSizeMb * 1024 * 1024;
      if (picked.bytes.length > maxBytes) {
        setState(() => _error = "${picked.name} is larger than ${requirement.maxFileSizeMb} MB.");
        return;
      }
      setState(() {
        _requiredFiles[requirement.id] = picked;
        _error = null;
      });
    } catch (_) {
      setState(() => _error = "Could not open the file picker.");
    }
  }

  Future<void> _pickOptional() async {
    try {
      final picked = await pickAttachmentFile(extensions: const ["pdf", "jpg", "jpeg", "png"]);
      if (picked == null || !mounted) {
        return;
      }
      setState(() => _optionalFiles.add(picked));
    } catch (_) {
      setState(() => _error = "Could not open the file picker.");
    }
  }

  Future<void> _submit() async {
    if (!_canSubmit || _selected == null) {
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<AuthController>().api;
    try {
      final created = await api.createRequest(
        documentTypeId: _selected!.id,
        copies: _copies,
        purpose: _purpose.text.trim(),
      );
      for (final entry in _requiredFiles.entries) {
        await api.uploadAttachment(
          requestId: created.id,
          requirementId: entry.key,
          fileBytes: entry.value.bytes,
          fileName: entry.value.name,
        );
      }
      for (final file in _optionalFiles) {
        await api.uploadAttachment(
          requestId: created.id,
          requirementId: null,
          fileBytes: file.bytes,
          fileName: file.name,
        );
      }
      final detail = await api.requestDetail(created.id);
      if (!mounted) {
        return;
      }
      final shell = ShellNavigation.maybeOf(context);
      if (shell != null) {
        Navigator.of(context).popUntil((route) => route.isFirst);
        shell.openRequests(
          detail: RequestDetailScreen(requestId: detail.id),
        );
      } else {
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(builder: (_) => RequestDetailScreen(requestId: detail.id)),
        );
      }
    } on ApiException catch (e) {
      if (mounted) {
        setState(() => _error = e.message);
      }
    } catch (e) {
      if (mounted) {
        setState(() => _error = e.toString());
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
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: const Text("New request"),
        backgroundColor: AppTheme.background,
      ),
      body: _loadingTypes
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 120),
              children: [
                if (_selected != null) _GuidelinesCard(type: _selected!),
                const SizedBox(height: 16),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text("Request details", style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                        const SizedBox(height: 14),
                        const Text("Number of copies", style: TextStyle(color: AppTheme.muted, fontSize: 13)),
                        const SizedBox(height: 8),
                        Row(
                          children: [
                            IconButton.filledTonal(
                              onPressed: _copies > 1 ? () => setState(() => _copies -= 1) : null,
                              icon: const Icon(Icons.remove),
                            ),
                            Padding(
                              padding: const EdgeInsets.symmetric(horizontal: 16),
                              child: Text("$_copies", style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                            ),
                            IconButton.filledTonal(
                              onPressed: _copies < 5 ? () => setState(() => _copies += 1) : null,
                              icon: const Icon(Icons.add),
                            ),
                          ],
                        ),
                        const SizedBox(height: 14),
                        TextField(
                          controller: _purpose,
                          maxLines: 3,
                          onChanged: (_) => setState(() {}),
                          decoration: const InputDecoration(
                            labelText: "Purpose",
                            hintText: "Scholarship, employment, board exam, transfer...",
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    const Expanded(
                      child: Text("Required documents", style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                      decoration: BoxDecoration(
                        color: const Color(0xFFE4EBDD),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        "$_requiredSelected of ${_mandatory.length} required selected",
                        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppTheme.navy),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                if (_requirements.isEmpty)
                  const Card(
                    child: Padding(
                      padding: EdgeInsets.all(16),
                      child: Text("No supporting documents are required for this type."),
                    ),
                  )
                else
                  ..._requirements.map((item) {
                    final picked = _requiredFiles[item.id];
                    return Card(
                      margin: const EdgeInsets.only(bottom: 10),
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Expanded(
                                  child: Text(item.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                                ),
                                Text(
                                  item.isMandatory ? "Required" : "Optional",
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.w600,
                                    color: item.isMandatory ? AppTheme.amber : AppTheme.muted,
                                  ),
                                ),
                              ],
                            ),
                            if (item.description.isNotEmpty) ...[
                              const SizedBox(height: 6),
                              Text(item.description, style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
                            ],
                            const SizedBox(height: 12),
                            if (picked != null)
                              Row(
                                children: [
                                  const Icon(Icons.insert_drive_file_outlined, color: AppTheme.navy),
                                  const SizedBox(width: 8),
                                  Expanded(child: Text(picked.name, maxLines: 1, overflow: TextOverflow.ellipsis)),
                                  IconButton(
                                    tooltip: "Replace",
                                    onPressed: () => _pickRequired(item),
                                    icon: const Icon(Icons.sync),
                                  ),
                                  IconButton(
                                    tooltip: "Remove",
                                    onPressed: () => setState(() => _requiredFiles.remove(item.id)),
                                    icon: const Icon(Icons.close),
                                  ),
                                ],
                              )
                            else
                              OutlinedButton.icon(
                                onPressed: () => _pickRequired(item),
                                icon: const Icon(Icons.upload_file),
                                label: const Text("Upload file"),
                                style: OutlinedButton.styleFrom(
                                  minimumSize: const Size.fromHeight(44),
                                  side: const BorderSide(color: Color(0xFFD8C8AE), style: BorderStyle.solid),
                                ),
                              ),
                          ],
                        ),
                      ),
                    );
                  }),
                const SizedBox(height: 8),
                const Text("Additional files (optional)", style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                const SizedBox(height: 10),
                for (var i = 0; i < _optionalFiles.length; i++)
                  Card(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: ListTile(
                      leading: const Icon(Icons.attach_file),
                      title: Text(_optionalFiles[i].name),
                      trailing: IconButton(
                        icon: const Icon(Icons.close),
                        onPressed: () => setState(() => _optionalFiles.removeAt(i)),
                      ),
                    ),
                  ),
                OutlinedButton.icon(
                  onPressed: _pickOptional,
                  icon: const Icon(Icons.add),
                  label: const Text("Add optional file"),
                ),
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Card(
                    color: const Color(0xFFF6CDC3),
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text(_error!, style: const TextStyle(color: Color(0xFF4A182C))),
                    ),
                  ),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  onPressed: _canSubmit ? _submit : null,
                  child: _busy
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                        )
                      : const Text("Submit request"),
                ),
              ],
            ),
    );
  }
}

class _GuidelinesCard extends StatelessWidget {
  const _GuidelinesCard({required this.type});

  final DocumentType type;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: const Color(0xFFF6E6BF),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(type.name, style: const TextStyle(fontWeight: FontWeight.w700)),
            if (type.guidelines.trim().isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(type.guidelines.trim()),
            ],
            if (type.requirements.isNotEmpty) ...[
              const SizedBox(height: 10),
              const Text("Required documents", style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
              const SizedBox(height: 4),
              ...type.requirements.map(
                (item) => Text("• ${item.name}${item.isMandatory ? "" : " (optional)"}"),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
