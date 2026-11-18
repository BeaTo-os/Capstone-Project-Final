import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";
import "../widgets/status_chip.dart";
import "attachments_screen.dart";
import "history_screen.dart";
import "staff_actions_screen.dart";
import "tracking_screen.dart";

class RequestDetailScreen extends StatefulWidget {
  const RequestDetailScreen({
    super.key,
    required this.requestId,
    this.staffMode = false,
  });

  final int requestId;
  final bool staffMode;

  @override
  State<RequestDetailScreen> createState() => _RequestDetailScreenState();
}

class _RequestDetailScreenState extends State<RequestDetailScreen> {
  late Future<DocumentRequest> _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthController>().api.requestDetail(widget.requestId);
  }

  Future<void> _reload() async {
    setState(() {
      _future = context.read<AuthController>().api.requestDetail(widget.requestId);
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<DocumentRequest>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const Scaffold(body: Center(child: CircularProgressIndicator()));
        }
        if (snapshot.hasError || snapshot.data == null) {
          return Scaffold(
            appBar: AppBar(title: const Text("Request")),
            body: EmptyState(
              icon: Icons.error_outline,
              title: "Request not found",
              message: snapshot.error?.toString() ?? "Try again later.",
            ),
          );
        }
        final request = snapshot.data!;
        final submitted = request.submittedAt == null
            ? ""
            : DateFormat.yMMMMd().add_jm().format(request.submittedAt!.toLocal());
        return Scaffold(
          appBar: AppBar(title: Text(request.requestNumber)),
          body: RefreshIndicator(
            onRefresh: _reload,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(request.documentTypeName, style: Theme.of(context).textTheme.titleLarge),
                    ),
                    StatusChip(status: request.status),
                  ],
                ),
                const SizedBox(height: 8),
                if (submitted.isNotEmpty) Text("Submitted $submitted"),
                if (widget.staffMode) ...[
                  Text("Student: ${request.studentName?.isNotEmpty == true ? request.studentName : request.studentUsername}"),
                  if ((request.studentNumber ?? "").isNotEmpty) Text("Student no.: ${request.studentNumber}"),
                ],
                const SizedBox(height: 8),
                Text("Copies: ${request.copies}"),
                const SizedBox(height: 8),
                Text("Purpose: ${request.purpose}"),
                if ((request.releaseInstructions ?? "").isNotEmpty) ...[
                  const SizedBox(height: 16),
                  Card(
                    color: const Color(0xFFE8F5E9),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Text(request.releaseInstructions!),
                    ),
                  ),
                ],
                if ((request.rejectionReason ?? "").isNotEmpty) ...[
                  const SizedBox(height: 16),
                  Card(
                    color: const Color(0xFFFFEBEE),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Text("Rejected: ${request.rejectionReason}"),
                    ),
                  ),
                ],
                const SizedBox(height: 16),
                const Text("Attachments", style: TextStyle(fontWeight: FontWeight.w700)),
                if (request.attachments.isEmpty)
                  const Text("No files uploaded yet.")
                else
                  ...request.attachments.map((item) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: const Icon(Icons.attach_file),
                        title: Text(item.originalName),
                      )),
                const SizedBox(height: 16),
                OutlinedButton(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(builder: (_) => TrackingScreen(request: request)),
                    );
                  },
                  child: const Text("Open status tracking"),
                ),
                const SizedBox(height: 8),
                OutlinedButton(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(builder: (_) => HistoryScreen(requestId: request.id)),
                    );
                  },
                  child: const Text("View full history"),
                ),
                if (!widget.staffMode && request.canUpload) ...[
                  const SizedBox(height: 8),
                  FilledButton.tonal(
                    onPressed: () async {
                      await Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => AttachmentsScreen(
                            request: request,
                            documentType: request.documentType ??
                                DocumentType(
                                  id: request.documentTypeId ?? 0,
                                  code: "",
                                  name: request.documentTypeName,
                                  description: "",
                                  guidelines: "",
                                  processingDays: 0,
                                ),
                          ),
                        ),
                      );
                      _reload();
                    },
                    child: const Text("Upload more files"),
                  ),
                ],
                if (widget.staffMode) ...[
                  const SizedBox(height: 8),
                  FilledButton(
                    onPressed: () async {
                      await Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => StaffActionsScreen(request: request)),
                      );
                      _reload();
                    },
                    child: const Text("Verify / process / release"),
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }
}
