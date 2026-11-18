import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../models/models.dart";
import "../services/api_client.dart";
import "../services/auth_controller.dart";
import "../widgets/status_chip.dart";

const deliveryMethods = {
  "campus_pickup": "Campus pickup",
  "authorized_representative": "Authorized representative",
  "courier": "Courier",
};

class StaffActionsScreen extends StatefulWidget {
  const StaffActionsScreen({super.key, required this.request});

  final DocumentRequest request;

  @override
  State<StaffActionsScreen> createState() => _StaffActionsScreenState();
}

class _StaffActionsScreenState extends State<StaffActionsScreen> {
  final _notes = TextEditingController();
  final _recipient = TextEditingController();
  String _delivery = "campus_pickup";
  int? _staffId;
  List<UserAccount> _staff = [];
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _loadStaff();
  }

  @override
  void dispose() {
    _notes.dispose();
    _recipient.dispose();
    super.dispose();
  }

  Future<void> _loadStaff() async {
    try {
      final staff = await context.read<AuthController>().api.staffList();
      if (mounted) {
        setState(() => _staff = staff);
      }
    } on ApiException {
      // Assignment is optional if the staff list cannot load.
    }
  }

  Future<void> _run(Future<void> Function() action) async {
    setState(() => _busy = true);
    try {
      await action();
      if (mounted) {
        Navigator.of(context).pop();
      }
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
    final request = widget.request;
    final api = context.read<AuthController>().api;
    final canVerify = request.status == "submitted" || request.status == "under_verification";
    final canProcess = request.status == "for_processing";
    final canRelease = request.status == "ready_for_release";
    return Scaffold(
      appBar: AppBar(title: const Text("Process request")),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(request.requestNumber, style: Theme.of(context).textTheme.titleLarge),
          StatusChip(status: request.status),
          const SizedBox(height: 12),
          TextFormField(
            controller: _notes,
            maxLines: 3,
            decoration: const InputDecoration(labelText: "Notes / rejection reason"),
          ),
          const SizedBox(height: 16),
          if (canVerify) ...[
            FilledButton(
              onPressed: _busy
                  ? null
                  : () => _run(() => api.verifyRequest(request.id, decision: "accept", notes: _notes.text)),
              child: const Text("Accept requirements"),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _run(() => api.verifyRequest(request.id, decision: "reject", notes: _notes.text)),
              child: const Text("Reject request"),
            ),
          ],
          if (canProcess) ...[
            FilledButton(
              onPressed: _busy
                  ? null
                  : () => _run(
                        () => api.updateStatus(
                          request.id,
                          status: "ready_for_release",
                          notes: _notes.text,
                        ),
                      ),
              child: const Text("Mark ready for release"),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _run(() => api.updateStatus(request.id, status: "rejected", notes: _notes.text)),
              child: const Text("Reject during processing"),
            ),
          ],
          if (canRelease) ...[
            TextFormField(
              controller: _recipient,
              decoration: const InputDecoration(labelText: "Recipient name"),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _delivery,
              decoration: const InputDecoration(labelText: "Delivery method"),
              items: [
                for (final entry in deliveryMethods.entries)
                  DropdownMenuItem(value: entry.key, child: Text(entry.value)),
              ],
              onChanged: (value) => setState(() => _delivery = value ?? _delivery),
            ),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: _busy
                  ? null
                  : () => _run(() async {
                        if (_recipient.text.trim().isEmpty) {
                          throw ApiException("Recipient name is required.");
                        }
                        await api.releaseRequest(
                          request.id,
                          recipientName: _recipient.text.trim(),
                          deliveryMethod: _delivery,
                          notes: _notes.text,
                        );
                      }),
              child: const Text("Record release"),
            ),
          ],
          const SizedBox(height: 24),
          const Text("Assign personnel", style: TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          DropdownButtonFormField<int>(
            initialValue: _staffId,
            decoration: const InputDecoration(labelText: "Records personnel"),
            items: [
              for (final person in _staff)
                DropdownMenuItem(value: person.id, child: Text(person.displayName)),
            ],
            onChanged: (value) => setState(() => _staffId = value),
          ),
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: _busy || _staffId == null
                ? null
                : () => _run(() => api.assignRequest(request.id, staffId: _staffId!, notes: _notes.text)),
            child: const Text("Assign request"),
          ),
        ],
      ),
    );
  }
}
