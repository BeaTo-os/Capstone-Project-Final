import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";
import "../config/theme.dart";
import "../widgets/notifications_button.dart";
import "../widgets/status_chip.dart";
import "request_detail_screen.dart";

class RequestListScreen extends StatefulWidget {
  const RequestListScreen({
    super.key,
    this.title = "My requests",
    this.staffMode = false,
  });

  final String title;
  final bool staffMode;

  @override
  State<RequestListScreen> createState() => _RequestListScreenState();
}

/// Status chips shown on the staff queue.
const _staffChips = {
  "all": "All",
  "submitted": "Submitted",
  "under_verification": "Under Verification",
  "for_processing": "For Processing",
  "returned": "Returned",
  "ready_for_release": "Ready for Release",
  "released": "Released",
  "rejected": "Rejected",
};

class _RequestListScreenState extends State<RequestListScreen> {
  late Future<List<DocumentRequest>> _future;
  String? _status;
  /// Staff filter key: all, verify, processing, ready, or any chip key.
  String _staffFilter = "all";
  final _search = TextEditingController();

  static const filters = {
    null: "All",
    "submitted": "Submitted",
    "under_verification": "Under Verification",
    "for_processing": "For Processing",
    "ready_for_release": "Ready for Release",
    "released": "Released",
    "returned": "Returned",
    "rejected": "Rejected",
  };

  @override
  void initState() {
    super.initState();
    _search.addListener(_onSearchChanged);
    _future = _load();
  }

  @override
  void dispose() {
    _search.removeListener(_onSearchChanged);
    _search.dispose();
    super.dispose();
  }

  void _onSearchChanged() {
    if (mounted) {
      setState(() {});
    }
  }

  Future<List<DocumentRequest>> _load() async {
    final apiStatus = _status == "returned" ? "submitted" : _status;
    final items = await context.read<AuthController>().api.requests(
      status: widget.staffMode ? null : apiStatus,
      search: widget.staffMode ? null : _search.text.trim(),
    );
    if (!widget.staffMode && _status == "returned") {
      return items.where((item) => item.needsCorrection).toList();
    }
    if (!widget.staffMode && _status == "submitted") {
      return items.where((item) => !item.needsCorrection).toList();
    }
    return items;
  }

  Future<void> _reload() async {
    setState(() => _future = _load());
    await _future;
  }

  void _setStaffFilter(String key) {
    setState(() => _staffFilter = key);
  }

  bool _matchesFilter(DocumentRequest item) {
    switch (_staffFilter) {
      case "all":
        return true;
      case "verify":
        return item.status == "submitted" || item.status == "under_verification";
      case "processing":
        return item.status == "for_processing";
      case "ready":
        return item.status == "ready_for_release";
      case "returned":
        return item.needsCorrection;
      case "submitted":
        return item.status == "submitted" && !item.needsCorrection;
      default:
        return item.status == _staffFilter;
    }
  }

  List<DocumentRequest> _visible(List<DocumentRequest> items) {
    final query = _search.text.trim().toLowerCase();
    return items.where((item) {
      if (!_matchesFilter(item)) {
        return false;
      }
      if (query.isEmpty) {
        return true;
      }
      final haystack = [
        item.requestNumber,
        item.documentTypeName,
        item.studentName ?? "",
        item.studentNumber ?? "",
      ].join(" ").toLowerCase();
      return haystack.contains(query);
    }).toList();
  }

  Future<void> _open(DocumentRequest item) async {
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => RequestDetailScreen(
          requestId: item.id,
          staffMode: widget.staffMode,
        ),
      ),
    );
    if (mounted) {
      await _reload();
    }
  }

  @override
  Widget build(BuildContext context) {
    if (widget.staffMode) {
      return _staffScaffold();
    }
    return _studentScaffold();
  }

  Widget _staffScaffold() {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: FutureBuilder<List<DocumentRequest>>(
          future: _future,
          builder: (context, snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return Column(
                children: [
                  const _StaffHeader(),
                  const Expanded(child: Center(child: CircularProgressIndicator())),
                ],
              );
            }
            if (snapshot.hasError) {
              return Column(
                children: [
                  const _StaffHeader(),
                  Expanded(
                    child: EmptyState(
                      icon: Icons.wifi_off,
                      title: "Could not load requests",
                      message: snapshot.error.toString(),
                    ),
                  ),
                ],
              );
            }
            final all = snapshot.data ?? [];
            final isAdmin = context.watch<AuthController>().user?.isAdmin == true;
            final visible = _visible(all);
            final released = all.where((item) => item.status == "released").length;
            // Active work: everything assigned that is not yet released or rejected.
            final inProgress = all
                .where((item) => item.status != "released" && item.status != "rejected")
                .length;

            return RefreshIndicator(
              onRefresh: _reload,
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.only(bottom: 28),
                children: [
                  const _StaffHeader(),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
                    child: Row(
                      children: [
                        Expanded(
                          child: _WorkloadCard(
                            label: "All Requests",
                            value: "${all.length}",
                            icon: Icons.layers_outlined,
                            accent: AppTheme.navy,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _WorkloadCard(
                            label: "In Progress",
                            value: "$inProgress",
                            icon: Icons.autorenew,
                            accent: AppTheme.amber,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _WorkloadCard(
                            label: "Released",
                            value: "$released",
                            icon: Icons.check_circle_outline,
                            accent: AppTheme.emerald,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 20),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 20),
                    child: Text(
                      isAdmin ? "All requests (${all.length})" : "Assigned queue (${all.length})",
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: AppTheme.text),
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 10, 16, 0),
                    child: TextField(
                      controller: _search,
                      textInputAction: TextInputAction.search,
                      decoration: InputDecoration(
                        isDense: true,
                        hintText: "Search request number or student",
                        prefixIcon: const Icon(Icons.search, size: 20),
                        suffixIcon: _search.text.isEmpty
                            ? null
                            : IconButton(
                                tooltip: "Clear search",
                                onPressed: _search.clear,
                                icon: const Icon(Icons.close, size: 18),
                              ),
                        contentPadding: const EdgeInsets.symmetric(vertical: 12),
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Row(
                      children: [
                        for (final entry in _staffChips.entries)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: ChoiceChip(
                              label: Text(entry.value),
                              selected: _staffFilter == entry.key,
                              onSelected: (_) => _setStaffFilter(entry.key),
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  if (visible.isEmpty)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                      child: EmptyState(
                        icon: Icons.inbox_outlined,
                        title: all.isEmpty
                            ? (isAdmin ? "No requests yet" : "No assigned requests")
                            : "No matching requests",
                        message: all.isEmpty
                            ? (isAdmin
                                ? "Submitted document requests will appear here."
                                : "Requests assigned to you will appear here.")
                            : "Try another search or filter.",
                      ),
                    )
                  else
                    ...visible.map(
                      (item) => Padding(
                        padding: const EdgeInsets.fromLTRB(16, 0, 16, 10),
                        child: _StaffRequestCard(item: item, onTap: () => _open(item)),
                      ),
                    ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _studentScaffold() {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: Text(widget.title),
        actions: const [NotificationsButton()],
      ),
      body: Column(
        children: [
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
            child: Row(
              children: [
                for (final entry in filters.entries)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(
                      label: Text(entry.value),
                      selected: _status == entry.key,
                      onSelected: (_) {
                        setState(() {
                          _status = entry.key;
                          _future = _load();
                        });
                      },
                    ),
                  ),
              ],
            ),
          ),
          Expanded(
            child: FutureBuilder<List<DocumentRequest>>(
              future: _future,
              builder: (context, snapshot) {
                if (snapshot.connectionState != ConnectionState.done) {
                  return const Center(child: CircularProgressIndicator());
                }
                if (snapshot.hasError) {
                  return EmptyState(
                    icon: Icons.wifi_off,
                    title: "Could not load requests",
                    message: snapshot.error.toString(),
                  );
                }
                final items = snapshot.data ?? [];
                if (items.isEmpty) {
                  return const EmptyState(
                    icon: Icons.inbox_outlined,
                    title: "No requests",
                    message: "Submitted requests will appear here with their unique numbers.",
                  );
                }
                return RefreshIndicator(
                  onRefresh: _reload,
                  child: ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: items.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final item = items[index];
                      final when = item.submittedAt == null
                          ? ""
                          : DateFormat.yMMMd().add_jm().format(item.submittedAt!.toLocal());
                      return Card(
                        child: ListTile(
                          title: Text(item.requestNumber, style: const TextStyle(fontWeight: FontWeight.w700)),
                          subtitle: Text(
                            [
                              item.documentTypeName,
                              if (when.isNotEmpty) when,
                            ].join(" · "),
                          ),
                          trailing: StatusChip(status: item.needsCorrection ? "returned" : item.status),
                          onTap: () => _open(item),
                        ),
                      );
                    },
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _StaffHeader extends StatelessWidget {
  const _StaffHeader();

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthController>().user;
    final first = (user?.firstName ?? "").trim();
    final greeting = first.isEmpty ? "Hello!" : "Hello, $first!";
    final subtitle = user?.isAdmin == true
        ? "Administrator · All Requests"
        : "Records Personnel · Assigned Queue";

    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 16, 8, 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  greeting,
                  style: const TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.text,
                    height: 1.2,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  subtitle,
                  style: const TextStyle(
                    fontSize: 13,
                    color: AppTheme.muted,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ),
          const NotificationsButton(color: AppTheme.navy),
        ],
      ),
    );
  }
}

class _WorkloadCard extends StatelessWidget {
  const _WorkloadCard({
    required this.label,
    required this.value,
    required this.icon,
    required this.accent,
  });

  final String label;
  final String value;
  final IconData icon;
  final Color accent;

  /// Display-only summary card (not a filter button).
  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(minHeight: 96),
      padding: const EdgeInsets.fromLTRB(12, 12, 10, 12),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFD8C8AE)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 28,
            height: 28,
            decoration: BoxDecoration(
              color: accent.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(icon, size: 16, color: accent),
          ),
          const SizedBox(height: 10),
          Text(
            value,
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: AppTheme.text, height: 1),
          ),
          const SizedBox(height: 4),
          Text(
            label,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(fontSize: 11, height: 1.2, color: AppTheme.muted, fontWeight: FontWeight.w600),
          ),
        ],
      ),
    );
  }
}

class _StaffRequestCard extends StatelessWidget {
  const _StaffRequestCard({required this.item, required this.onTap});

  final DocumentRequest item;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final when = item.submittedAt == null ? "" : DateFormat.yMMMd().add_jm().format(item.submittedAt!.toLocal());
    final student = (item.studentName ?? "").trim();
    final meta = [
      if (student.isNotEmpty) student,
      if (when.isNotEmpty) when,
    ].join(" · ");
    final tint = _documentTint(item.documentTypeName);

    return Material(
      color: AppTheme.surface,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      shadowColor: Colors.transparent,
      borderRadius: BorderRadius.circular(AppTheme.cardRadius),
      child: InkWell(
        borderRadius: BorderRadius.circular(AppTheme.cardRadius),
        hoverColor: const Color(0xFFF5EFE2),
        splashColor: const Color(0xFFE4EBDD),
        highlightColor: const Color(0xFFF1E8D2),
        onTap: onTap,
        child: Ink(
          decoration: BoxDecoration(
            color: AppTheme.surface,
            borderRadius: BorderRadius.circular(AppTheme.cardRadius),
            border: Border.all(color: const Color(0xFFD8C8AE)),
          ),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 6, 12),
            child: Row(
              children: [
                Container(
                  width: 40,
                  height: 40,
                  decoration: BoxDecoration(
                    color: tint.background,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Icon(Icons.description_outlined, color: tint.foreground, size: 20),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        item.requestNumber,
                        style: const TextStyle(fontWeight: FontWeight.w800, color: AppTheme.text),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        item.documentTypeName,
                        style: const TextStyle(color: AppTheme.muted, fontSize: 13),
                      ),
                      if (meta.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Row(
                          children: [
                            const Icon(Icons.person_outline, size: 14, color: AppTheme.muted),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                meta,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(fontSize: 12, color: AppTheme.muted),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                StatusChip(status: item.needsCorrection ? "returned" : item.status),
                const Icon(Icons.chevron_right, color: AppTheme.muted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _DocumentTint {
  const _DocumentTint(this.background, this.foreground);

  final Color background;
  final Color foreground;
}

_DocumentTint _documentTint(String name) {
  final key = name.toUpperCase();
  if (key.contains("COE") || key.contains("ENROLL")) {
    return const _DocumentTint(Color(0xFFE4EBDD), Color(0xFF103324));
  }
  if (key.contains("COG") || key.contains("GRADE")) {
    return const _DocumentTint(Color(0xFFF5EFE2), Color(0xFF7A5410));
  }
  if (key.contains("TOR") || key.contains("TRANSCRIPT")) {
    return const _DocumentTint(Color(0xFFD8C8AE), Color(0xFF103324));
  }
  return const _DocumentTint(Color(0xFFE4EBDD), AppTheme.navy);
}
