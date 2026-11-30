import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";
import "../widgets/greeting_header.dart";
import "../widgets/status_chip.dart";
import "request_detail_screen.dart";

class HomeDashboardScreen extends StatefulWidget {
  const HomeDashboardScreen({super.key});

  @override
  State<HomeDashboardScreen> createState() => _HomeDashboardScreenState();
}

class _HomeDashboardScreenState extends State<HomeDashboardScreen> {
  late Future<List<DocumentRequest>> _future;
  String? _statusFilter;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<DocumentRequest>> _load() {
    return context.read<AuthController>().api.requests();
  }

  Future<void> _reload() async {
    setState(() => _future = _load());
    await _future;
  }

  void _openRequest(DocumentRequest item) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => RequestDetailScreen(requestId: item.id)),
    ).then((_) => _reload());
  }

  bool _isSubmitted(DocumentRequest request) => request.status == "submitted";

  bool _isInProgress(DocumentRequest request) {
    return request.status == "under_verification" ||
        request.status == "for_processing" ||
        request.status == "ready_for_release";
  }

  List<DocumentRequest> _filtered(List<DocumentRequest> all) {
    if (_statusFilter == null) {
      return all;
    }
    if (_statusFilter == "returned") {
      return all.where((item) => item.needsCorrection).toList();
    }
    return all.where((item) => item.status == _statusFilter && !item.needsCorrection).toList();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: FutureBuilder<List<DocumentRequest>>(
          future: _future,
          builder: (context, snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return const Column(
                children: [
                  GreetingHeader(),
                  Expanded(child: Center(child: CircularProgressIndicator())),
                ],
              );
            }
            if (snapshot.hasError) {
              return Column(
                children: [
                  const GreetingHeader(),
                  Expanded(
                    child: EmptyState(
                      icon: Icons.wifi_off,
                      title: "Home unavailable",
                      message: snapshot.error.toString(),
                      action: FilledButton.tonal(
                        onPressed: _reload,
                        child: const Text("Try again"),
                      ),
                    ),
                  ),
                ],
              );
            }
            final requests = snapshot.data ?? [];
            final filtered = _filtered(requests);
            final submitted = requests.where(_isSubmitted).length;
            final inProgress = requests.where(_isInProgress).length;
            final released = requests.where((r) => r.status == "released").length;

            return RefreshIndicator(
              onRefresh: _reload,
              child: ListView(
                padding: const EdgeInsets.only(bottom: 100),
                children: [
                  const GreetingHeader(),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Row(
                      children: [
                        Expanded(
                          child: _StatCard(
                            label: "Submitted",
                            value: "$submitted",
                            icon: Icons.inbox_outlined,
                            accent: AppTheme.navy,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _StatCard(
                            label: "In Progress",
                            value: "$inProgress",
                            icon: Icons.autorenew,
                            accent: AppTheme.amber,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _StatCard(
                            label: "Released",
                            value: "$released",
                            icon: Icons.check_circle_outline,
                            accent: AppTheme.emerald,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 22),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 20),
                    child: Text(
                      "My requests (${requests.length})",
                      style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: AppTheme.text),
                    ),
                  ),
                  const SizedBox(height: 10),
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Row(
                      children: [
                        for (final entry in _filters.entries)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: ChoiceChip(
                              label: Text(entry.value),
                              selected: _statusFilter == entry.key,
                              onSelected: (_) => setState(() => _statusFilter = entry.key),
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  if (filtered.isEmpty)
                    const Padding(
                      padding: EdgeInsets.all(24),
                      child: EmptyState(
                        icon: Icons.inbox_outlined,
                        title: "No requests yet",
                        message: "Tap + to start a new document request.",
                      ),
                    )
                  else
                    ...filtered.map(
                      (item) => Padding(
                        padding: const EdgeInsets.fromLTRB(16, 0, 16, 10),
                        child: _RequestCard(item: item, onTap: () => _openRequest(item)),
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

  static const _filters = {
    null: "All",
    "submitted": "Submitted",
    "under_verification": "Under Verification",
    "for_processing": "For Processing",
    "ready_for_release": "Ready for Release",
    "released": "Released",
    "returned": "Returned",
    "rejected": "Rejected",
  };
}

class _StatCard extends StatelessWidget {
  const _StatCard({
    required this.label,
    required this.value,
    required this.icon,
    required this.accent,
  });

  final String label;
  final String value;
  final IconData icon;
  final Color accent;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(minHeight: 108),
      padding: const EdgeInsets.fromLTRB(10, 12, 10, 12),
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

class _RequestCard extends StatelessWidget {
  const _RequestCard({required this.item, required this.onTap});

  final DocumentRequest item;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final when = item.submittedAt == null
        ? ""
        : DateFormat.yMMMd().add_jm().format(item.submittedAt!.toLocal());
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
            padding: const EdgeInsets.fromLTRB(12, 12, 8, 12),
            child: Row(
              children: [
                Container(
                  width: 42,
                  height: 42,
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
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              item.requestNumber,
                              style: const TextStyle(fontWeight: FontWeight.w800, color: AppTheme.text),
                            ),
                          ),
                          StatusChip(
                            status: item.needsCorrection ? "returned" : item.status,
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(item.documentTypeName, style: const TextStyle(color: AppTheme.muted)),
                      if (when.isNotEmpty) ...[
                        const SizedBox(height: 2),
                        Text(when, style: const TextStyle(fontSize: 12, color: AppTheme.muted)),
                      ],
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: AppTheme.muted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
