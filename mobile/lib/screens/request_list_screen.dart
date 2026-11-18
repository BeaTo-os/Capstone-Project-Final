import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";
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

class _RequestListScreenState extends State<RequestListScreen> {
  late Future<List<DocumentRequest>> _future;
  String? _status;
  final _search = TextEditingController();

  static const filters = {
    null: "All",
    "submitted": "Submitted",
    "under_verification": "Verification",
    "for_processing": "Processing",
    "ready_for_release": "Ready",
    "released": "Released",
    "rejected": "Rejected",
  };

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<List<DocumentRequest>> _load() {
    return context.read<AuthController>().api.requests(
      status: _status,
      search: _search.text.trim(),
    );
  }

  Future<void> _reload() async {
    setState(() => _future = _load());
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: Column(
        children: [
          if (widget.staffMode)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
              child: TextField(
                controller: _search,
                decoration: InputDecoration(
                  hintText: "Search request number or student",
                  suffixIcon: IconButton(
                    icon: const Icon(Icons.search),
                    onPressed: _reload,
                  ),
                ),
                onSubmitted: (_) => _reload(),
              ),
            ),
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
                              if (widget.staffMode && (item.studentName ?? "").trim().isNotEmpty) item.studentName,
                              if (when.isNotEmpty) when,
                            ].join(" · "),
                          ),
                          trailing: StatusChip(status: item.status),
                          onTap: () async {
                            await Navigator.of(context).push(
                              MaterialPageRoute(
                                builder: (_) => RequestDetailScreen(
                                  requestId: item.id,
                                  staffMode: widget.staffMode,
                                ),
                              ),
                            );
                            _reload();
                          },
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
