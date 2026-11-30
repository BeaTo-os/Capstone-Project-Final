import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/api_client.dart";
import "../services/attachment_picker.dart";
import "../services/auth_controller.dart";
import "home_shell.dart";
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
  late DocumentRequest _request = widget.request;
  late List<DocumentRequirement> _requirements = widget.documentType.requirements;
  int? _uploadingId;
  String? _error;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<void> _refresh() async {
    final api = context.read<AuthController>().api;
    try {
      final detail = await api.requestDetail(widget.request.id);
      var requirements = widget.documentType.requirements;
      if (requirements.isEmpty) {
        final types = await api.documentTypes();
        for (final type in types) {
          if (type.id == (detail.documentTypeId ?? widget.documentType.id)) {
            requirements = type.requirements;
            break;
          }
        }
      }
      if (!mounted) {
        return;
      }
      setState(() {
        _request = detail;
        _requirements = requirements;
        _error = null;
      });
    } catch (e) {
      if (!mounted) {
        return;
      }
      setState(() {
        _error = e is ApiException ? e.message : "Could not refresh uploaded files. You can still choose a file.";
      });
    }
  }

  RequestAttachment? _fileFor(DocumentRequirement requirement) {
    // API returns attachments ordered by -uploaded_at (newest first).
    for (final item in _request.attachments) {
      if (item.requirementId == requirement.id) {
        return item;
      }
    }
    return null;
  }

  int get _requiredCount => _requirements.where((item) => item.isMandatory).length;

  int get _requiredUploadedCount {
    return _requirements.where((item) => item.isMandatory && _fileFor(item) != null).length;
  }

  List<String> _extensions(DocumentRequirement requirement) {
    return requirement.allowedExtensions
        .split(",")
        .map((item) => item.trim().replaceAll(".", "").toLowerCase())
        .where((item) => item.isNotEmpty)
        .toList();
  }

  String _formatSize(int? bytes) {
    if (bytes == null || bytes <= 0) {
      return "";
    }
    if (bytes < 1024) {
      return "$bytes B";
    }
    final kb = bytes / 1024;
    if (kb < 1024) {
      return "${kb.toStringAsFixed(1)} KB";
    }
    return "${(kb / 1024).toStringAsFixed(1)} MB";
  }

  Future<void> _pick(DocumentRequirement requirement) async {
    final extensions = _extensions(requirement);
    late final PickedAttachment file;
    try {
      final picked = await pickAttachmentFile(extensions: extensions);
      if (picked == null) {
        return;
      }
      file = picked;
    } catch (error) {
      if (mounted) {
        setState(() => _error = "Could not open the file picker. Try a PDF, JPG, or PNG.");
      }
      return;
    }
    final maxBytes = requirement.maxFileSizeMb * 1024 * 1024;
    if (file.bytes.length > maxBytes) {
      setState(() => _error = "${file.name} is larger than ${requirement.maxFileSizeMb} MB.");
      return;
    }
    final extension = file.extension ?? "";
    if (extensions.isNotEmpty && extension.isNotEmpty && !extensions.contains(extension)) {
      setState(() => _error = "Please upload a ${extensions.join(", ").toUpperCase()} file.");
      return;
    }

    if (!mounted) {
      return;
    }
    final api = context.read<AuthController>().api;
    setState(() {
      _uploadingId = requirement.id;
      _error = null;
    });
    try {
      await api.uploadAttachment(
        requestId: widget.request.id,
        requirementId: requirement.id,
        fileBytes: file.bytes,
        fileName: file.name,
      );
      await _refresh();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text("${file.name} uploaded.")),
        );
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = error is ApiException ? error.message : "Upload failed. Check that Django is running on port 8000.");
      }
    } finally {
      if (mounted) {
        setState(() => _uploadingId = null);
      }
    }
  }

  Future<void> _openDetail() async {
    final missing = _requirements.where((item) => item.isMandatory && _fileFor(item) == null).toList();
    if (missing.isNotEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Upload required file: ${missing.first.name}")),
      );
      return;
    }
    if (_request.needsCorrection) {
      try {
        await context.read<AuthController>().api.resubmitRequest(widget.request.id);
        if (!mounted) {
          return;
        }
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Corrected files resubmitted for verification.")),
        );
      } catch (error) {
        if (!mounted) {
          return;
        }
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(error.toString())),
        );
        return;
      }
    }
    final shell = ShellNavigation.maybeOf(context);
    if (shell != null) {
      Navigator.of(context).popUntil((route) => route.isFirst);
      shell.openRequests(
        detail: RequestDetailScreen(requestId: widget.request.id),
      );
      return;
    }
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => RequestDetailScreen(requestId: widget.request.id)),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Upload attachments")),
      body: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Text(_request.requestNumber, style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: 4),
                Text(
                  widget.documentType.name.isEmpty ? _request.documentTypeName : widget.documentType.name,
                  style: const TextStyle(color: Color(0xFF6B6354)),
                ),
                const SizedBox(height: 12),
                const Text(
                  "Attach a clear photo or PDF for each requirement. The Records Office uses these files to verify your request.",
                ),
                if (_requiredCount > 0) ...[
                  const SizedBox(height: 12),
                  Text(
                    "Required files uploaded: $_requiredUploadedCount of $_requiredCount",
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 8),
                  LinearProgressIndicator(
                    value: _requiredCount == 0 ? 1 : _requiredUploadedCount / _requiredCount,
                    minHeight: 6,
                  ),
                ],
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
                const SizedBox(height: 16),
                if (_requirements.isEmpty)
                  const Card(
                    child: Padding(
                      padding: EdgeInsets.all(16),
                      child: Text("No attachments are required for this document. You can continue to tracking."),
                    ),
                  )
                else
                  ..._requirements.map(_requirementCard),
                const SizedBox(height: 24),
                if (_requiredCount > 0 && _requiredUploadedCount < _requiredCount) ...[
                  Text(
                    "Upload all required files ($_requiredUploadedCount of $_requiredCount) before continuing.",
                    style: const TextStyle(color: Color(0xFF4A182C), fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 12),
                ],
                FilledButton(
                  onPressed: _uploadingId == null && _requiredUploadedCount >= _requiredCount
                      ? () => _openDetail()
                      : null,
                  child: Text(
                    _request.needsCorrection ? "Resubmit for verification" : "Continue to tracking",
                  ),
                ),
              ],
            ),
    );
  }

  Widget _requirementCard(DocumentRequirement item) {
    final uploaded = _fileFor(item);
    final uploading = _uploadingId == item.id;
    final extensions = _extensions(item).map((ext) => ext.toUpperCase()).join(", ");
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(item.name, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: item.isMandatory ? const Color(0xFFF6E6BF) : const Color(0xFFEDE7D8),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    item.isMandatory ? "Required" : "Optional",
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                ),
              ],
            ),
            if (item.description.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(item.description),
            ],
            const SizedBox(height: 6),
            Text(
              "Accepted: $extensions · Max ${item.maxFileSizeMb} MB",
              style: const TextStyle(color: Color(0xFF6B6354), fontSize: 13),
            ),
            const SizedBox(height: 12),
            if (uploaded != null)
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFDFE9D9),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.check_circle, color: Color(0xFF2F6B3F)),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(uploaded.originalName, style: const TextStyle(fontWeight: FontWeight.w600)),
                          if (uploaded.fileSize != null)
                            Text(_formatSize(uploaded.fileSize), style: const TextStyle(fontSize: 12, color: Color(0xFF6B6354))),
                        ],
                      ),
                    ),
                  ],
                ),
              )
            else
              Container(
                width: double.infinity,
                padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 12),
                decoration: BoxDecoration(
                  color: const Color(0xFFF5EFE2),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: const Color(0xFFD8C8AE)),
                ),
                child: const Column(
                  children: [
                    Icon(Icons.cloud_upload_outlined, size: 36, color: Color(0xFF103324)),
                    SizedBox(height: 8),
                    Text("Choose a PDF, JPG, or PNG from your device"),
                  ],
                ),
              ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: uploading || _uploadingId != null ? null : () => _pick(item),
              icon: uploading
                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : Icon(uploaded == null ? Icons.upload_file : Icons.sync),
              label: Text(uploading ? "Uploading..." : (uploaded == null ? "Choose file" : "Replace file")),
            ),
          ],
        ),
      ),
    );
  }
}
