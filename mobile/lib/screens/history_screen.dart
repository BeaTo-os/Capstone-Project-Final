import "package:material_ui/material_ui.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/auth_controller.dart";
import "../widgets/empty_state.dart";

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key, required this.requestId});

  final int requestId;

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  late Future<List<RequestHistory>> _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthController>().api.requestHistory(widget.requestId);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Request history")),
      body: FutureBuilder<List<RequestHistory>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return EmptyState(
              icon: Icons.error_outline,
              title: "History unavailable",
              message: snapshot.error.toString(),
            );
          }
          final items = snapshot.data ?? [];
          if (items.isEmpty) {
            return const EmptyState(
              icon: Icons.history,
              title: "No history yet",
              message: "Status changes will appear here with the staff member who made them.",
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.all(16),
            itemCount: items.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) {
              final item = items[index];
              final when = item.createdAt == null
                  ? ""
                  : DateFormat.yMMMd().add_jm().format(item.createdAt!.toLocal());
              return ListTile(
                title: Text("${statusLabel(item.fromStatus)} → ${statusLabel(item.toStatus)}"),
                subtitle: Text(
                  [
                    if ((item.performedByName ?? "").isNotEmpty) "By ${item.performedByName}",
                    if (when.isNotEmpty) when,
                    if (item.notes.isNotEmpty) item.notes,
                  ].join("\n"),
                ),
                isThreeLine: item.notes.isNotEmpty,
              );
            },
          );
        },
      ),
    );
  }
}
