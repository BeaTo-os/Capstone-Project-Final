import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../models/models.dart";
import "../services/auth_controller.dart";
import "../services/open_link.dart";
import "../widgets/empty_state.dart";
import "../widgets/status_chip.dart";
import "attachments_screen.dart";
import "history_screen.dart";
import "staff_actions_screen.dart";

const _workflowSteps = [
  "submitted",
  "under_verification",
  "for_processing",
  "ready_for_release",
  "released",
];

String statusExplanation(DocumentRequest request) {
  if (request.needsCorrection) {
    return "Please review the Records Office remarks and submit the required corrections.";
  }
  switch (request.status) {
    case "submitted":
      return "Your request has been submitted and is waiting for review.";
    case "under_verification":
      return "Your request and uploaded requirements are currently being reviewed.";
    case "for_processing":
      return "Your request has passed verification and is being processed.";
    case "ready_for_release":
      return "Your document is ready. Please follow the release instructions.";
    case "released":
      return "Your document has been released and the request is complete.";
    case "rejected":
      return "Your request has been rejected. Please review the reason provided.";
    default:
      return "Track this request for updates from the Records Office.";
  }
}

String _formatBytes(int? bytes) {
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

String _fileTypeLabel(String name) {
  final dot = name.lastIndexOf(".");
  if (dot < 0 || dot == name.length - 1) {
    return "File";
  }
  return name.substring(dot + 1).toUpperCase();
}

DateTime? _timestampForStep(DocumentRequest request, String step) {
  DateTime? found;
  for (final item in request.history) {
    if (item.toStatus != step || item.createdAt == null) {
      continue;
    }
    if (found == null || item.createdAt!.isBefore(found)) {
      found = item.createdAt;
    }
  }
  if (step == "submitted" && found == null) {
    return request.submittedAt;
  }
  return found;
}

int _workflowIndex(DocumentRequest request) {
  if (request.status == "rejected") {
    return -1;
  }
  if (request.needsCorrection) {
    return 0;
  }
  final index = _workflowSteps.indexOf(request.status);
  return index < 0 ? 0 : index;
}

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
  bool _timelineExpanded = false;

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

  Future<void> _openReplace(DocumentRequest request) async {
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
            ? null
            : DateFormat.yMMMMd().add_jm().format(request.submittedAt!.toLocal());
        final displayStatus = request.needsCorrection ? "returned" : request.status;

        return Scaffold(
          backgroundColor: AppTheme.background,
          appBar: AppBar(
            title: const Text("Request details"),
            backgroundColor: AppTheme.background,
          ),
          body: RefreshIndicator(
            onRefresh: _reload,
            child: ListView(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 120),
              children: [
                _HeaderCard(
                  requestNumber: request.requestNumber,
                  documentType: request.documentTypeName,
                  status: displayStatus,
                  submittedLabel: submitted,
                ),
                const SizedBox(height: 12),
                _StatusSummaryCard(
                  status: displayStatus,
                  explanation: statusExplanation(request),
                ),
                if (request.isReadyForRelease ||
                    (request.status == "released" &&
                        (request.releaseInstructionsBanner ?? "").isNotEmpty)) ...[
                  const SizedBox(height: 12),
                  _AlertCard(
                    title: "Release instructions",
                    body: request.releaseInstructionsBanner ??
                        "Bring a valid ID to the Records Office and present this request number.",
                    color: const Color(0xFFE4EBDD),
                    titleColor: const Color(0xFF103324),
                  ),
                ],
                if ((request.rejectionReason ?? "").isNotEmpty) ...[
                  const SizedBox(height: 12),
                  _AlertCard(
                    title: "Rejection reason",
                    body: request.rejectionReason!,
                    color: const Color(0xFFF6CDC3),
                    titleColor: const Color(0xFF4A182C),
                  ),
                ],
                if (!widget.staffMode && request.needsCorrection) ...[
                  const SizedBox(height: 12),
                  _AlertCard(
                    title: "Records Office remarks",
                    body: request.correctionRemarks ??
                        "Please re-upload clearer or complete files, then resubmit.",
                    color: const Color(0xFFF5EFE2),
                    titleColor: const Color(0xFF7A5410),
                  ),
                ],
                if (widget.staffMode) ...[
                  const SizedBox(height: 12),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text("Student", style: TextStyle(fontWeight: FontWeight.w700)),
                          const SizedBox(height: 6),
                          Text(
                            request.studentName?.isNotEmpty == true
                                ? request.studentName!
                                : (request.studentUsername ?? "—"),
                          ),
                          if ((request.studentNumber ?? "").isNotEmpty)
                            Text(request.studentNumber!, style: const TextStyle(color: AppTheme.muted)),
                          const SizedBox(height: 10),
                          Text(
                            "Assigned personnel: ${(request.assignedToName ?? "").isNotEmpty ? request.assignedToName : "Unassigned"}",
                            style: const TextStyle(fontSize: 13, color: AppTheme.muted, fontWeight: FontWeight.w600),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
                const SizedBox(height: 12),
                _InfoCard(
                  copies: request.copies,
                  purpose: request.purpose,
                  submittedLabel: submitted,
                ),
                const SizedBox(height: 12),
                _AttachmentsCard(
                  request: request,
                  canReplace: !widget.staffMode && request.needsCorrection,
                  onReplace: () => _openReplace(request),
                ),
                const SizedBox(height: 12),
                _ProgressCard(
                  request: request,
                  expanded: _timelineExpanded,
                  onToggle: () => setState(() => _timelineExpanded = !_timelineExpanded),
                ),
                if (!widget.staffMode && request.needsCorrection) ...[
                  const SizedBox(height: 16),
                  FilledButton.tonal(
                    onPressed: () => _openReplace(request),
                    child: const Text("Upload replacement file"),
                  ),
                  const SizedBox(height: 8),
                  FilledButton(
                    onPressed: () async {
                      try {
                        await context.read<AuthController>().api.resubmitRequest(request.id);
                        if (!context.mounted) {
                          return;
                        }
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text("Request resubmitted for verification.")),
                        );
                        _reload();
                      } catch (error) {
                        if (!context.mounted) {
                          return;
                        }
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(content: Text(error.toString())),
                        );
                      }
                    },
                    child: const Text("Resubmit request"),
                  ),
                ],
                if (widget.staffMode) ...[
                  const SizedBox(height: 16),
                  Builder(
                    builder: (context) {
                      final user = context.watch<AuthController>().user;
                      final isAdmin = user?.isAdmin == true;
                      if (isAdmin) {
                        final canAssign = request.status == "submitted" ||
                            request.status == "under_verification";
                        if (canAssign) {
                          return FilledButton(
                            onPressed: () async {
                              await Navigator.of(context).push(
                                MaterialPageRoute(
                                  builder: (_) => StaffActionsScreen(
                                    request: request,
                                    assignOnly: true,
                                  ),
                                ),
                              );
                              _reload();
                            },
                            child: Text(
                              (request.assignedToName ?? "").isNotEmpty
                                  ? "Reassign records personnel"
                                  : "Assign records personnel",
                            ),
                          );
                        }
                        return const Card(
                          child: Padding(
                            padding: EdgeInsets.all(14),
                            child: Text(
                              "Monitoring only. Verification, processing, and release are handled by the assigned records personnel.",
                              style: TextStyle(color: AppTheme.muted, fontSize: 13),
                            ),
                          ),
                        );
                      }
                      if (request.needsCorrection) {
                        return const Card(
                          child: Padding(
                            padding: EdgeInsets.all(14),
                            child: Text(
                              "Waiting for the student to upload corrected files and resubmit.",
                              style: TextStyle(color: AppTheme.muted, fontSize: 13),
                            ),
                          ),
                        );
                      }
                      if (request.status == "released" || request.status == "rejected") {
                        return const SizedBox.shrink();
                      }
                      return FilledButton(
                        onPressed: () async {
                          await Navigator.of(context).push(
                            MaterialPageRoute(builder: (_) => StaffActionsScreen(request: request)),
                          );
                          _reload();
                        },
                        child: const Text("Update status"),
                      );
                    },
                  ),
                ],
                if (request.history.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  TextButton(
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => HistoryScreen(requestId: request.id)),
                      );
                    },
                    child: const Text("View detailed history log"),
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

class _HeaderCard extends StatelessWidget {
  const _HeaderCard({
    required this.requestNumber,
    required this.documentType,
    required this.status,
    required this.submittedLabel,
  });

  final String requestNumber;
  final String documentType;
  final String status;
  final String? submittedLabel;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Text(
                    requestNumber,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.w800,
                      color: AppTheme.text,
                    ),
                  ),
                ),
                StatusChip(status: status),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              documentType,
              style: const TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w600,
                color: AppTheme.text,
              ),
            ),
            if (submittedLabel != null) ...[
              const SizedBox(height: 6),
              Text(
                "Submitted $submittedLabel",
                style: const TextStyle(fontSize: 13, color: AppTheme.muted),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _StatusSummaryCard extends StatelessWidget {
  const _StatusSummaryCard({
    required this.status,
    required this.explanation,
  });

  final String status;
  final String explanation;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              "Current status",
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14, color: AppTheme.muted),
            ),
            const SizedBox(height: 8),
            Text(
              statusLabel(status),
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17, color: AppTheme.text),
            ),
            const SizedBox(height: 6),
            Text(explanation, style: const TextStyle(height: 1.35, color: AppTheme.text)),
          ],
        ),
      ),
    );
  }
}

class _AlertCard extends StatelessWidget {
  const _AlertCard({
    required this.title,
    required this.body,
    required this.color,
    required this.titleColor,
  });

  final String title;
  final String body;
  final Color color;
  final Color titleColor;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: color,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: TextStyle(fontWeight: FontWeight.w800, color: titleColor)),
            const SizedBox(height: 8),
            Text(body),
          ],
        ),
      ),
    );
  }
}

class _InfoCard extends StatelessWidget {
  const _InfoCard({
    required this.copies,
    required this.purpose,
    required this.submittedLabel,
  });

  final int copies;
  final String purpose;
  final String? submittedLabel;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text("Request information", style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
            const SizedBox(height: 12),
            _InfoRow(label: "Copies", value: "$copies"),
            _InfoRow(label: "Purpose", value: purpose.isEmpty ? "—" : purpose),
            if (submittedLabel != null) _InfoRow(label: "Date submitted", value: submittedLabel!),
          ],
        ),
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 110,
            child: Text(label, style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
          ),
          Expanded(
            child: Text(value, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
          ),
        ],
      ),
    );
  }
}

class _AttachmentsCard extends StatelessWidget {
  const _AttachmentsCard({
    required this.request,
    required this.canReplace,
    required this.onReplace,
  });

  final DocumentRequest request;
  final bool canReplace;
  final VoidCallback onReplace;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Expanded(
                  child: Text("Attachments", style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                ),
                if (canReplace)
                  TextButton(
                    onPressed: onReplace,
                    child: const Text("Replace"),
                  ),
              ],
            ),
            const SizedBox(height: 8),
            if (request.attachments.isEmpty)
              const Text("No files uploaded yet.", style: TextStyle(color: AppTheme.muted))
            else
              ...request.attachments.map((item) {
                final size = _formatBytes(item.fileSize);
                final type = _fileTypeLabel(item.originalName);
                final meta = [
                  type,
                  if (size.isNotEmpty) size,
                  "Uploaded",
                ].join(" · ");
                final url = (item.fileUrl ?? "").trim();
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFFF5EFE2),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFFD8C8AE)),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.insert_drive_file_outlined, color: AppTheme.navy),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                item.originalName,
                                style: const TextStyle(fontWeight: FontWeight.w600),
                              ),
                              const SizedBox(height: 2),
                              Text(meta, style: const TextStyle(fontSize: 12, color: AppTheme.muted)),
                            ],
                          ),
                        ),
                        if (url.isNotEmpty)
                          IconButton(
                            tooltip: "View / download",
                            onPressed: () => openLink(url),
                            icon: const Icon(Icons.open_in_new, size: 20),
                          ),
                      ],
                    ),
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }
}

class _ProgressCard extends StatelessWidget {
  const _ProgressCard({
    required this.request,
    required this.expanded,
    required this.onToggle,
  });

  final DocumentRequest request;
  final bool expanded;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) {
    final current = _workflowIndex(request);
    final rejected = request.status == "rejected";

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Expanded(
                  child: Text("Request progress", style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                ),
                TextButton(
                  onPressed: onToggle,
                  child: Text(expanded ? "Show less" : "Show more"),
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (!expanded)
              _CompactTimeline(current: current, rejected: rejected, returned: request.needsCorrection)
            else
              _ExpandedTimeline(request: request, current: current, rejected: rejected),
            if (rejected) ...[
              const SizedBox(height: 12),
              const Text(
                "This request ended at Rejected and did not continue through the remaining stages.",
                style: TextStyle(fontSize: 12, color: AppTheme.muted),
              ),
            ],
            if (request.needsCorrection) ...[
              const SizedBox(height: 12),
              const Text(
                "Waiting on your corrections before verification continues.",
                style: TextStyle(fontSize: 12, color: AppTheme.muted),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _CompactTimeline extends StatelessWidget {
  const _CompactTimeline({
    required this.current,
    required this.rejected,
    required this.returned,
  });

  final int current;
  final bool rejected;
  final bool returned;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        for (var i = 0; i < _workflowSteps.length; i++) ...[
          if (i > 0)
            Expanded(
              child: Container(
                height: 2,
                color: (!rejected && current >= i) || (rejected && i == 1 && current >= 0)
                    ? AppTheme.navy
                    : const Color(0xFFD8C8AE),
              ),
            ),
          _StepDot(
            completed: !rejected && current > i,
            current: !rejected && current == i,
            upcoming: rejected ? i > 0 : current < i,
            returnedHere: returned && i == 0,
          ),
        ],
      ],
    );
  }
}

class _StepDot extends StatelessWidget {
  const _StepDot({
    required this.completed,
    required this.current,
    required this.upcoming,
    this.returnedHere = false,
  });

  final bool completed;
  final bool current;
  final bool upcoming;
  final bool returnedHere;

  @override
  Widget build(BuildContext context) {
    Color color;
    IconData icon;
    if (returnedHere) {
      color = AppTheme.amber;
      icon = Icons.error_outline;
    } else if (completed) {
      color = AppTheme.emerald;
      icon = Icons.check;
    } else if (current) {
      color = AppTheme.navy;
      icon = Icons.radio_button_checked;
    } else {
      color = const Color(0xFF9A927F);
      icon = Icons.circle_outlined;
    }
    return Container(
      width: 28,
      height: 28,
      decoration: BoxDecoration(
        color: upcoming && !returnedHere ? Colors.white : color.withValues(alpha: 0.15),
        shape: BoxShape.circle,
        border: Border.all(color: color, width: 1.5),
      ),
      child: Icon(icon, size: 14, color: color),
    );
  }
}

class _ExpandedTimeline extends StatelessWidget {
  const _ExpandedTimeline({
    required this.request,
    required this.current,
    required this.rejected,
  });

  final DocumentRequest request;
  final int current;
  final bool rejected;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        for (var i = 0; i < _workflowSteps.length; i++)
          _ExpandedStep(
            status: _workflowSteps[i],
            completed: !rejected && current > i,
            current: !rejected && current == i,
            upcoming: rejected ? i > 0 : current < i,
            returnedHere: request.needsCorrection && i == 0,
            timestamp: _timestampForStep(request, _workflowSteps[i]),
          ),
      ],
    );
  }
}

class _ExpandedStep extends StatelessWidget {
  const _ExpandedStep({
    required this.status,
    required this.completed,
    required this.current,
    required this.upcoming,
    required this.returnedHere,
    required this.timestamp,
  });

  final String status;
  final bool completed;
  final bool current;
  final bool upcoming;
  final bool returnedHere;
  final DateTime? timestamp;

  @override
  Widget build(BuildContext context) {
    String caption;
    if (returnedHere) {
      caption = "Returned for corrections";
    } else if (completed) {
      caption = "Completed";
    } else if (current) {
      caption = "Current step";
    } else {
      caption = "Upcoming";
    }
    final when = timestamp == null ? null : DateFormat.yMMMd().add_jm().format(timestamp!.toLocal());

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _StepDot(
            completed: completed,
            current: current,
            upcoming: upcoming,
            returnedHere: returnedHere,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(statusLabel(status), style: const TextStyle(fontWeight: FontWeight.w700)),
                Text(caption, style: const TextStyle(fontSize: 12, color: AppTheme.muted)),
                if (when != null && (completed || current || returnedHere))
                  Text(when, style: const TextStyle(fontSize: 12, color: AppTheme.muted)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
