import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
import '../models/models.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../widgets/common.dart';
import 'borrowing_screens.dart';

const reservationStatusFilters = <String, String>{
  '': 'All',
  'PENDING': 'Pending',
  'APPROVED': 'Approved',
  'READY_FOR_ISSUANCE': 'Ready',
  'ISSUED': 'Issued',
  'COMPLETED': 'Completed',
  'REJECTED': 'Rejected',
  'CANCELLED': 'Cancelled',
};

/// Lists reservations. Borrowers see their own; staff see all authorized reservations.
class ReservationsScreen extends StatefulWidget {
  const ReservationsScreen({super.key, this.initialStatus = ''});
  final String initialStatus;

  @override
  State<ReservationsScreen> createState() => _ReservationsScreenState();
}

class _ReservationsScreenState extends State<ReservationsScreen> {
  late String _status = widget.initialStatus;
  final _listKey = GlobalKey<PagedListState<Reservation>>();

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    return PagedList<Reservation>(
      key: _listKey,
      emptyMessage: _status == 'PENDING'
          ? 'No pending reservations awaiting review.'
          : 'No reservations found for this filter.',
      emptyIcon: Icons.event_busy,
      loader: (page) => api.reservations(status: _status, page: page),
      header: SizedBox(
        height: 54,
        child: ListView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          children: [
            for (final entry in reservationStatusFilters.entries)
              Padding(
                padding: const EdgeInsets.only(right: 6),
                child: ChoiceChip(
                  label: Text(entry.value),
                  selected: _status == entry.key,
                  onSelected: (_) {
                    setState(() => _status = entry.key);
                    WidgetsBinding.instance.addPostFrameCallback((_) => _listKey.currentState?.refresh());
                  },
                ),
              ),
          ],
        ),
      ),
      itemBuilder: (context, r) => Card(
        child: ListTile(
          contentPadding: const EdgeInsets.all(14),
          title: Row(
            children: [
              Expanded(child: Text(r.reference, style: const TextStyle(fontWeight: FontWeight.bold))),
              StatusChip(status: r.status, label: r.statusDisplay),
            ],
          ),
          subtitle: Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${r.equipmentName} (${r.assetCode}) × ${r.quantity}'),
                if (context.read<AuthProvider>().user!.isStaff) Text('Borrower: ${r.borrowerName}'),
                Text('${fmtDateTime(r.start)} → ${fmtDateTime(r.end)}',
                    style: const TextStyle(fontSize: 12, color: Colors.grey)),
              ],
            ),
          ),
          onTap: () async {
            await Navigator.of(context).push<bool>(
              MaterialPageRoute(builder: (_) => ReservationDetailScreen(reservationId: r.id)),
            );
            _listKey.currentState?.refresh();
          },
        ),
      ),
    );
  }
}

class ReservationDetailScreen extends StatefulWidget {
  const ReservationDetailScreen({super.key, required this.reservationId});
  final int reservationId;

  @override
  State<ReservationDetailScreen> createState() => _ReservationDetailScreenState();
}

class _ReservationDetailScreenState extends State<ReservationDetailScreen> {
  int _reloadToken = 0;
  bool _busy = false;
  bool _changed = false;

  Future<String?> _askRemarks(String title, {required bool required, String hint = 'Remarks'}) async {
    final ctrl = TextEditingController();
    final formKey = GlobalKey<FormState>();
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: ctrl,
            maxLines: 3,
            decoration: InputDecoration(labelText: hint),
            validator: required ? (v) => Validators.minLength(v, 2, 'Remarks') : null,
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(minimumSize: const Size(100, 44)),
            onPressed: () {
              if (formKey.currentState!.validate()) Navigator.pop(ctx, ctrl.text.trim());
            },
            child: const Text('Confirm'),
          ),
        ],
      ),
    );
    return result;
  }

  Future<void> _run(Future<void> Function(ApiClient api) action, String success) async {
    setState(() => _busy = true);
    try {
      await action(context.read<ApiClient>());
      _changed = true;
      if (mounted) showSnack(context, success);
      setState(() => _reloadToken++);
    } on ApiException catch (e) {
      if (mounted) showSnack(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    final user = context.read<AuthProvider>().user!;
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) Navigator.of(context).pop(_changed);
      },
      child: Scaffold(
        appBar: AppBar(title: const Text('Reservation Details')),
        body: AsyncBody<Reservation>(
          key: ValueKey(_reloadToken),
          loader: () => api.reservationDetail(widget.reservationId),
          builder: (context, r, reload) => ListView(
            padding: const EdgeInsets.all(12),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(r.reference, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                          ),
                          StatusChip(status: r.status, label: r.statusDisplay),
                        ],
                      ),
                      const Divider(height: 24),
                      InfoRow('Equipment', '${r.equipmentName} (${r.assetCode})'),
                      InfoRow('Location', r.equipmentLocation),
                      InfoRow('Borrower', '${r.borrowerName} ${r.borrowerUniversityId.isEmpty ? '' : '(${r.borrowerUniversityId})'}'),
                      InfoRow('Quantity', '${r.quantity}'),
                      InfoRow('Start', fmtDateTime(r.start)),
                      InfoRow('End', fmtDateTime(r.end)),
                      InfoRow('Submitted', fmtDateTime(r.submittedAt)),
                      InfoRow('Purpose', r.purpose),
                      if (r.reviewerName.isNotEmpty) ...[
                        const Divider(height: 24),
                        InfoRow('Reviewed by', r.reviewerName),
                        InfoRow('Reviewed at', fmtDateTime(r.reviewedAt)),
                        InfoRow('Remarks', r.reviewRemarks),
                      ],
                      if (r.status == 'CANCELLED') InfoRow('Cancel reason', r.cancellationReason),
                    ],
                  ),
                ),
              ),
              if (r.borrowingId != null)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.swap_horiz),
                    title: const Text('View borrowing transaction'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push<bool>(
                      MaterialPageRoute(builder: (_) => BorrowingDetailScreen(borrowingId: r.borrowingId!)),
                    ),
                  ),
                ),
              Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (user.isStaff && r.status == 'PENDING') ...[
                      FilledButton.icon(
                        key: const Key('approve_button'),
                        onPressed: _busy
                            ? null
                            : () async {
                                final note = await _askRemarks('Approve reservation', required: false, hint: 'Approval notes (optional)');
                                if (note == null) return;
                                await _run((a) => a.approveReservation(r.id, remarks: note), 'Reservation approved');
                              },
                        icon: const Icon(Icons.check_circle_outline),
                        label: const Text('Approve'),
                      ),
                      const SizedBox(height: 8),
                      FilledButton.tonalIcon(
                        onPressed: _busy
                            ? null
                            : () async {
                                final note = await _askRemarks('Approve & mark ready', required: false, hint: 'Pickup notes (optional)');
                                if (note == null) return;
                                await _run((a) => a.approveReservation(r.id, remarks: note, markReady: true),
                                    'Approved and ready for issuance');
                              },
                        icon: const Icon(Icons.inventory_2_outlined),
                        label: const Text('Approve & Mark Ready'),
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton.icon(
                        key: const Key('reject_button'),
                        style: OutlinedButton.styleFrom(
                            foregroundColor: AppTheme.danger, minimumSize: const Size.fromHeight(48)),
                        onPressed: _busy
                            ? null
                            : () async {
                                final note = await _askRemarks('Reject reservation',
                                    required: true, hint: 'Reason for rejection (required)');
                                if (note == null) return;
                                await _run((a) => a.rejectReservation(r.id, note), 'Reservation rejected');
                              },
                        icon: const Icon(Icons.cancel_outlined),
                        label: const Text('Reject'),
                      ),
                    ],
                    if (user.isStaff && r.status == 'APPROVED')
                      FilledButton.tonalIcon(
                        onPressed: _busy ? null : () => _run((a) => a.markReady(r.id), 'Marked ready for issuance'),
                        icon: const Icon(Icons.inventory_2_outlined),
                        label: const Text('Mark Ready for Issuance'),
                      ),
                    if (user.isStaff && r.isIssuable) ...[
                      const SizedBox(height: 8),
                      FilledButton.icon(
                        key: const Key('issue_button'),
                        onPressed: _busy
                            ? null
                            : () async {
                                final ok = await Navigator.of(context).push<bool>(
                                  MaterialPageRoute(builder: (_) => IssueScreen(reservation: r)),
                                );
                                if (ok == true) {
                                  _changed = true;
                                  setState(() => _reloadToken++);
                                }
                              },
                        icon: const Icon(Icons.outbox),
                        label: const Text('Issue Equipment'),
                      ),
                    ],
                    if (r.isCancellable) ...[
                      const SizedBox(height: 8),
                      OutlinedButton.icon(
                        key: const Key('cancel_button'),
                        style: OutlinedButton.styleFrom(
                            foregroundColor: AppTheme.danger, minimumSize: const Size.fromHeight(48)),
                        onPressed: _busy
                            ? null
                            : () async {
                                final note = await _askRemarks('Cancel reservation',
                                    required: false, hint: 'Reason (optional)');
                                if (note == null) return;
                                await _run((a) => a.cancelReservation(r.id, reason: note), 'Reservation cancelled');
                              },
                        icon: const Icon(Icons.event_busy),
                        label: const Text('Cancel Reservation'),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Borrower reservation form with backend availability checking.
class ReservationFormScreen extends StatefulWidget {
  const ReservationFormScreen({super.key, required this.equipment});
  final Equipment equipment;

  @override
  State<ReservationFormScreen> createState() => _ReservationFormScreenState();
}

class _ReservationFormScreenState extends State<ReservationFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final _purpose = TextEditingController();
  final _qty = TextEditingController(text: '1');
  late DateTime _start = _roundUp(DateTime.now().add(const Duration(hours: 2)));
  late DateTime _end = _start.add(const Duration(hours: 4));
  Map<String, dynamic>? _availability;
  bool _checking = false;
  bool _submitting = false;
  String? _dateError;

  static DateTime _roundUp(DateTime d) =>
      DateTime(d.year, d.month, d.day, d.hour, d.minute >= 30 ? 30 : 0).add(const Duration(minutes: 30));

  @override
  void dispose() {
    _purpose.dispose();
    _qty.dispose();
    super.dispose();
  }

  Future<DateTime?> _pick(DateTime initial) async {
    final date = await showDatePicker(
      context: context,
      initialDate: initial,
      firstDate: DateTime.now().subtract(const Duration(days: 1)),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (date == null || !mounted) return null;
    final time = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(initial));
    if (time == null) return null;
    return DateTime(date.year, date.month, date.day, time.hour, time.minute);
  }

  bool _validateDates() {
    String? err;
    if (!_end.isAfter(_start)) {
      err = 'End date/time must be after the start date/time.';
    } else if (_start.isBefore(DateTime.now().subtract(const Duration(minutes: 5)))) {
      err = 'Start date/time cannot be in the past.';
    }
    setState(() => _dateError = err);
    return err == null;
  }

  int get _quantity => int.tryParse(_qty.text.trim()) ?? 1;

  Future<void> _check() async {
    if (!_validateDates()) return;
    if (Validators.positiveInt(_qty.text, max: widget.equipment.totalQuantity) != null) {
      _formKey.currentState!.validate();
      return;
    }
    setState(() {
      _checking = true;
      _availability = null;
    });
    try {
      final res = await context.read<ApiClient>().checkAvailability(
            equipmentId: widget.equipment.id,
            start: _start,
            end: _end,
            quantity: _quantity,
          );
      if (mounted) setState(() => _availability = res);
    } on ApiException catch (e) {
      if (mounted) showSnack(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _checking = false);
    }
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate() || !_validateDates()) return;
    setState(() => _submitting = true);
    try {
      final res = await context.read<ApiClient>().createReservation(
            equipmentId: widget.equipment.id,
            start: _start,
            end: _end,
            purpose: _purpose.text.trim(),
            quantity: _quantity,
          );
      if (!mounted) return;
      showSnack(context, 'Reservation ${res.reference} submitted for custodian review.');
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) showSnack(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final available = _availability?['available'] == true;
    return Scaffold(
      appBar: AppBar(title: const Text('Reserve Equipment')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(widget.equipment.name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            Text(widget.equipment.assetCode, style: const TextStyle(color: Colors.grey)),
            const SizedBox(height: 16),
            _DateTile(
              label: 'Start',
              value: _start,
              onTap: () async {
                final d = await _pick(_start);
                if (d != null) {
                  setState(() {
                    _start = d;
                    if (!_end.isAfter(_start)) _end = _start.add(const Duration(hours: 4));
                    _availability = null;
                  });
                }
              },
            ),
            const SizedBox(height: 10),
            _DateTile(
              label: 'End',
              value: _end,
              onTap: () async {
                final d = await _pick(_end);
                if (d != null) {
                  setState(() {
                    _end = d;
                    _availability = null;
                  });
                }
              },
            ),
            if (_dateError != null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(_dateError!, key: const Key('date_error'), style: const TextStyle(color: AppTheme.danger)),
              ),
            const SizedBox(height: 14),
            TextFormField(
              key: const Key('quantity_field'),
              controller: _qty,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                labelText: 'Quantity (max ${widget.equipment.totalQuantity})',
              ),
              validator: (v) => Validators.positiveInt(v, max: widget.equipment.totalQuantity),
              onChanged: (_) => setState(() => _availability = null),
            ),
            const SizedBox(height: 14),
            TextFormField(
              key: const Key('purpose_field'),
              controller: _purpose,
              maxLines: 3,
              decoration: const InputDecoration(labelText: 'Borrowing purpose', alignLabelWithHint: true),
              validator: (v) => Validators.minLength(v, 3, 'Purpose'),
            ),
            const SizedBox(height: 16),
            OutlinedButton.icon(
              key: const Key('check_availability'),
              onPressed: _checking ? null : _check,
              icon: _checking
                  ? const SizedBox(height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.search),
              label: const Text('Check Availability'),
              style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
            ),
            if (_availability != null)
              Container(
                margin: const EdgeInsets.only(top: 12),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: (available ? AppTheme.success : AppTheme.danger).withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Row(
                  children: [
                    Icon(available ? Icons.check_circle : Icons.warning_amber,
                        color: available ? AppTheme.success : AppTheme.danger),
                    const SizedBox(width: 10),
                    Expanded(child: Text(_availability!['reason']?.toString() ?? '')),
                  ],
                ),
              ),
            const SizedBox(height: 20),
            FilledButton(
              key: const Key('submit_reservation'),
              onPressed: _submitting ? null : _submit,
              child: _submitting
                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Text('Submit Reservation'),
            ),
            const SizedBox(height: 8),
            const Text(
              'Availability is always re-validated by the server when you submit.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12, color: Colors.grey),
            ),
          ],
        ),
      ),
    );
  }
}

class _DateTile extends StatelessWidget {
  const _DateTile({required this.label, required this.value, required this.onTap});
  final String label;
  final DateTime value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(10),
        child: InputDecorator(
          decoration: InputDecoration(labelText: label, suffixIcon: const Icon(Icons.calendar_month)),
          child: Text(fmtDateTime(value)),
        ),
      );
}
