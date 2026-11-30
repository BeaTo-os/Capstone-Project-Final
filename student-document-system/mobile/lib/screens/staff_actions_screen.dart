import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../models/models.dart";
import "../services/api_client.dart";
import "../services/auth_controller.dart";
import "../widgets/status_chip.dart";

const deliveryMethods = {
  "campus_pickup": "Student Pickup (In-Person)",
  "authorized_representative": "Authorized Representative",
};

class StaffActionsScreen extends StatefulWidget {
  const StaffActionsScreen({super.key, required this.request, this.assignOnly = false});

  final DocumentRequest request;
  final bool assignOnly;

  @override
  State<StaffActionsScreen> createState() => _StaffActionsScreenState();
}

class _StaffActionsScreenState extends State<StaffActionsScreen> {
  final _notes = TextEditingController();
  final _recipient = TextEditingController();
  String _delivery = "campus_pickup";
  bool _busy = false;
  List<UserAccount> _staffUsers = const [];
  bool _loadingStaff = false;
  int? _selectedStaffId;
  String? _staffError;

  @override
  void initState() {
    super.initState();
    final studentName = widget.request.studentName?.trim() ?? "";
    if (studentName.isNotEmpty) {
      _recipient.text = studentName;
    }
    if (widget.assignOnly) {
      _loadStaff();
    }
  }

  Future<void> _loadStaff() async {
    setState(() {
      _loadingStaff = true;
      _staffError = null;
    });
    try {
      final list = await context.read<AuthController>().api.staffList();
      if (!mounted) return;
      setState(() {
        _staffUsers = list;
        if (list.isNotEmpty) {
          _selectedStaffId = list.first.id;
        }
        _loadingStaff = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _staffError = e.message;
        _loadingStaff = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _staffError = e.toString();
        _loadingStaff = false;
      });
    }
  }

  @override
  void dispose() {
    _notes.dispose();
    _recipient.dispose();
    super.dispose();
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
    if (widget.assignOnly) {
      return Scaffold(
        backgroundColor: AppTheme.background,
        appBar: AppBar(title: const Text("Assign records personnel")),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(request.requestNumber, style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            StatusChip(status: request.needsCorrection ? "returned" : request.status),
            const SizedBox(height: 16),
            if (_loadingStaff)
              const Center(child: Padding(padding: EdgeInsets.all(24), child: CircularProgressIndicator()))
            else if (_staffError != null)
              Card(
                color: const Color(0xFFF6CDC3),
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Text(_staffError!, style: const TextStyle(color: Color(0xFF4A182C))),
                ),
              )
            else if (_staffUsers.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text("No active records personnel accounts are available for assignment."),
                ),
              )
            else ...[
              DropdownButtonFormField<int>(
                initialValue: _selectedStaffId,
                decoration: const InputDecoration(labelText: "Records personnel"),
                items: [
                  for (final staff in _staffUsers)
                    DropdownMenuItem(
                      value: staff.id,
                      child: Text("${staff.displayName} (${staff.username})"),
                    ),
                ],
                onChanged: _busy ? null : (value) => setState(() => _selectedStaffId = value),
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _notes,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: "Routing notes (optional)",
                  hintText: "e.g. Assign to Window 2 for verification",
                ),
              ),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: _busy || _selectedStaffId == null
                    ? null
                    : () => _run(
                          () => api.assignRequest(
                            request.id,
                            staffId: _selectedStaffId!,
                            notes: _notes.text.trim(),
                          ),
                        ),
                child: const Text("Assign request"),
              ),
            ],
          ],
        ),
      );
    }

    final canStartVerification = request.status == "submitted" && !request.needsCorrection;
    final canVerify = request.status == "under_verification" || canStartVerification;
    final canProcess = request.status == "for_processing";
    final canRelease = request.status == "ready_for_release";

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(title: const Text("Process request")),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(request.requestNumber, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          StatusChip(status: request.needsCorrection ? "returned" : request.status),
          const SizedBox(height: 16),
          TextFormField(
            controller: _notes,
            maxLines: 3,
            decoration: const InputDecoration(
              labelText: "Notes / remarks / rejection reason",
              hintText: "Required for return or reject actions",
            ),
          ),
          const SizedBox(height: 16),
          if (canStartVerification) ...[
            FilledButton(
              onPressed: _busy
                  ? null
                  : () => _run(
                        () => api.updateStatus(
                          request.id,
                          status: "under_verification",
                          notes: _notes.text.trim().isEmpty ? "Verification started." : _notes.text.trim(),
                        ),
                      ),
              child: const Text("Start verification"),
            ),
            const SizedBox(height: 8),
          ],
          if (canVerify) ...[
            FilledButton(
              onPressed: _busy
                  ? null
                  : () => _run(() => api.verifyRequest(request.id, decision: "accept", notes: _notes.text)),
              child: const Text("Approve to processing"),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _run(() async {
                        if (_notes.text.trim().isEmpty) {
                          throw ApiException("Remarks are required when returning for corrections.");
                        }
                        await api.returnForCorrection(request.id, notes: _notes.text.trim());
                      }),
              child: const Text("Return for corrections"),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              style: OutlinedButton.styleFrom(foregroundColor: AppTheme.danger),
              onPressed: _busy
                  ? null
                  : () => _run(() => api.verifyRequest(request.id, decision: "reject", notes: _notes.text)),
              child: const Text("Reject with reason"),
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
                          notes: _notes.text.trim().isEmpty
                              ? "Document ready for release."
                              : _notes.text.trim(),
                        ),
                      ),
              child: const Text("Mark ready for release"),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              style: OutlinedButton.styleFrom(foregroundColor: AppTheme.danger),
              onPressed: _busy
                  ? null
                  : () => _run(() => api.updateStatus(request.id, status: "rejected", notes: _notes.text)),
              child: const Text("Reject during processing"),
            ),
          ],
          if (canRelease) ...[
            TextFormField(
              controller: _recipient,
              decoration: InputDecoration(
                labelText: "Receiving person",
                hintText: _delivery == "authorized_representative"
                    ? "Representative's full name"
                    : "Student's full name",
              ),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _delivery,
              decoration: const InputDecoration(labelText: "Claiming Method"),
              items: [
                for (final entry in deliveryMethods.entries)
                  DropdownMenuItem(value: entry.key, child: Text(entry.value)),
              ],
              onChanged: (value) {
                final next = value ?? _delivery;
                final studentName = request.studentName?.trim() ?? "";
                setState(() {
                  if (next == "authorized_representative" && _recipient.text.trim() == studentName) {
                    _recipient.text = "";
                  } else if (next == "campus_pickup" && _recipient.text.trim().isEmpty) {
                    _recipient.text = studentName;
                  }
                  _delivery = next;
                });
              },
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
        ],
      ),
    );
  }
}
