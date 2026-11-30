import 'dart:typed_data';

import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
import '../models/models.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../widgets/common.dart';

const conditionOptions = <String, String>{
  'EXCELLENT': 'Excellent',
  'GOOD': 'Good',
  'FAIR': 'Fair',
  'DAMAGED': 'Damaged',
  'UNDER_MAINTENANCE': 'Under Maintenance',
};

/// Borrowings list. Tabs: Active, Overdue, History.
class BorrowingsScreen extends StatelessWidget {
  const BorrowingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 3,
      child: Column(
        children: [
          Material(
            color: Theme.of(context).colorScheme.surface,
            child: const TabBar(
              tabs: [Tab(text: 'Active'), Tab(text: 'Overdue'), Tab(text: 'History')],
            ),
          ),
          const Expanded(
            child: TabBarView(
              children: [
                BorrowingList(mode: BorrowingMode.active),
                BorrowingList(mode: BorrowingMode.overdue),
                BorrowingList(mode: BorrowingMode.history),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

enum BorrowingMode { active, overdue, history }

class BorrowingList extends StatefulWidget {
  const BorrowingList({super.key, required this.mode});
  final BorrowingMode mode;

  @override
  State<BorrowingList> createState() => _BorrowingListState();
}

class _BorrowingListState extends State<BorrowingList> with AutomaticKeepAliveClientMixin {
  final _key = GlobalKey<PagedListState<Borrowing>>();

  @override
  bool get wantKeepAlive => true;

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final api = context.read<ApiClient>();
    final isStaff = context.read<AuthProvider>().user!.isStaff;
    return PagedList<Borrowing>(
      key: _key,
      emptyMessage: switch (widget.mode) {
        BorrowingMode.active => 'No active borrowings.',
        BorrowingMode.overdue => 'Nothing is overdue. Everything is on schedule.',
        BorrowingMode.history => 'No returned equipment history yet.',
      },
      emptyIcon: Icons.assignment_turned_in_outlined,
      loader: (page) {
        switch (widget.mode) {
          case BorrowingMode.active:
            return api.borrowings(status: 'ACTIVE', page: page);
          case BorrowingMode.overdue:
            return api.borrowings(status: 'OVERDUE', page: page);
          case BorrowingMode.history:
            return api.borrowings(status: 'RETURNED', page: page);
        }
      },
      itemBuilder: (context, b) {
        final late = b.isOverdue && !b.isReturned;
        final danger = AppTheme.tone(context, AppTheme.danger);
        return RecordCard(
          reference: b.reference,
          status: StatusChip(status: b.status, label: b.statusDisplay),
          title: '${b.equipmentName} × ${b.quantity}',
          meta: [
            MetaLine(Icons.qr_code_2, b.assetCode),
            if (isStaff) MetaLine(Icons.person_outline, b.borrowerName),
            MetaLine(
              late ? Icons.alarm : Icons.event_available_outlined,
              b.isReturned ? 'Returned ${fmtDateTime(b.actualReturnAt)}' : 'Due ${fmtDateTime(b.expectedReturnAt)}',
              color: late ? danger : null,
              bold: late,
            ),
            if (b.status == 'OVERDUE')
              MetaLine(Icons.warning_amber_rounded, '${b.overdueDays} day(s) overdue', color: danger, bold: true),
          ],
          onTap: () async {
            await Navigator.of(context).push<bool>(
              MaterialPageRoute(builder: (_) => BorrowingDetailScreen(borrowingId: b.id)),
            );
            _key.currentState?.refresh();
          },
        );
      },
    );
  }
}

class BorrowingDetailScreen extends StatefulWidget {
  const BorrowingDetailScreen({super.key, required this.borrowingId});
  final int borrowingId;

  @override
  State<BorrowingDetailScreen> createState() => _BorrowingDetailScreenState();
}

class _BorrowingDetailScreenState extends State<BorrowingDetailScreen> {
  int _token = 0;
  bool _changed = false;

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
        appBar: AppBar(title: const Text('Borrowing Details')),
        body: AsyncBody<Borrowing>(
          key: ValueKey(_token),
          loader: () => api.borrowingDetail(widget.borrowingId),
          builder: (context, b, reload) => ListView(
            padding: AppSpacing.cardList,
            children: [
              if (b.status == 'OVERDUE')
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: AppSpacing.lg, vertical: AppSpacing.sm - 2),
                  child: InlineBanner(
                    icon: Icons.warning_amber_rounded,
                    color: AppTheme.danger,
                    title: 'Overdue',
                    text: '${b.overdueDays} day(s) past the expected return.',
                  ),
                ),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      DetailHeader(
                        title: b.reference,
                        status: StatusChip(status: b.status, label: b.statusDisplay),
                      ),
                      const Divider(height: 24),
                      InfoRow('Equipment', '${b.equipmentName} (${b.assetCode})'),
                      InfoRow('Location', b.equipmentLocation),
                      InfoRow('Borrower', b.borrowerName),
                      InfoRow('Reservation', b.reservationReference),
                      InfoRow('Quantity', '${b.quantity}'),
                      InfoRow('Issued', fmtDateTime(b.issuedAt)),
                      InfoRow('Expected return', fmtDateTime(b.expectedReturnAt)),
                      if (b.status == 'OVERDUE') InfoRow('Overdue', '${b.overdueDays} day(s)'),
                      InfoRow('Issued by', b.custodianName),
                      InfoRow('Release condition', b.conditionBeforeDisplay),
                      InfoRow('Accessories', b.accessories),
                      InfoRow('Release remarks', b.releaseRemarks),
                      if (b.isReturned) ...[
                        const Divider(height: 24),
                        InfoRow('Returned', fmtDateTime(b.actualReturnAt)),
                        InfoRow('Return condition', b.conditionOnReturnDisplay),
                        InfoRow('Missing items', b.missingAccessories),
                        InfoRow('Damage', b.damageReported ? 'Yes — ${b.damageNotes}' : 'None reported'),
                        InfoRow('Return remarks', b.returnRemarks),
                      ],
                    ],
                  ),
                ),
              ),
              if (user.isStaff && !b.isReturned)
                Padding(
                  padding: const EdgeInsets.all(AppSpacing.lg),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      FilledButton.icon(
                        key: const Key('process_return_button'),
                        onPressed: () async {
                          final ok = await Navigator.of(context).push<bool>(
                            MaterialPageRoute(builder: (_) => ReturnScreen(borrowing: b)),
                          );
                          if (ok == true) {
                            _changed = true;
                            setState(() => _token++);
                          }
                        },
                        icon: const Icon(Icons.assignment_return),
                        label: const Text('Process Return'),
                      ),
                      const SizedBox(height: 8),
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                        onPressed: () async {
                          try {
                            await api.sendReminder(b.id);
                            if (context.mounted) showSnack(context, 'Return reminder sent to ${b.borrowerName}.');
                          } on ApiException catch (e) {
                            if (context.mounted) showSnack(context, e.message, error: true);
                          }
                        },
                        icon: const Icon(Icons.notifications_active_outlined),
                        label: const Text('Send Return Reminder'),
                      ),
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

class IssueScreen extends StatefulWidget {
  const IssueScreen({super.key, required this.reservation});
  final Reservation reservation;

  @override
  State<IssueScreen> createState() => _IssueScreenState();
}

class _IssueScreenState extends State<IssueScreen> {
  final _formKey = GlobalKey<FormState>();
  final _accessories = TextEditingController();
  final _remarks = TextEditingController();
  String? _condition;
  late DateTime _expected;
  bool _busy = false;
  bool _verified = false;

  @override
  void initState() {
    super.initState();
    final end = widget.reservation.end;
    _expected = (end != null && end.isAfter(DateTime.now()))
        ? end
        : DateTime.now().add(const Duration(days: 1));
  }

  @override
  void dispose() {
    _accessories.dispose();
    _remarks.dispose();
    super.dispose();
  }

  Future<void> _pickExpected() async {
    final date = await showDatePicker(
      context: context,
      initialDate: _expected,
      firstDate: DateTime.now(),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (date == null || !mounted) return;
    final time = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(_expected));
    if (time == null) return;
    setState(() => _expected = DateTime(date.year, date.month, date.day, time.hour, time.minute));
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    if (!_expected.isAfter(DateTime.now())) {
      showSnack(context, 'Expected return must be in the future.', error: true);
      return;
    }
    if (!_verified) {
      showSnack(context, 'Please confirm that borrower and equipment were verified.', error: true);
      return;
    }
    setState(() => _busy = true);
    try {
      final b = await context.read<ApiClient>().issueEquipment(
            reservationId: widget.reservation.id,
            expectedReturnAt: _expected,
            conditionBeforeRelease: _condition,
            accessories: _accessories.text.trim(),
            remarks: _remarks.text.trim(),
          );
      if (!mounted) return;
      showSnack(context, 'Issued as ${b.reference}.');
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) showSnack(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = widget.reservation;
    return Scaffold(
      appBar: AppBar(title: const Text('Issue Equipment')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: AppSpacing.page,
          children: [
            Card(
              margin: EdgeInsets.zero,
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    InfoRow('Reservation', r.reference),
                    InfoRow('Borrower', '${r.borrowerName} ${r.borrowerUniversityId}'),
                    InfoRow('Equipment', '${r.equipmentName} (${r.assetCode})'),
                    InfoRow('Quantity', '${r.quantity}'),
                    InfoRow('Reserved window', '${fmtDateTime(r.start)} → ${fmtDateTime(r.end)}'),
                  ],
                ),
              ),
            ),
            FormSection(title: 'Release details', children: [
              InkWell(
                onTap: _pickExpected,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                child: InputDecorator(
                  decoration: const InputDecoration(
                    labelText: 'Expected return date/time',
                    suffixIcon: Icon(Icons.calendar_month),
                  ),
                  child: Text(fmtDateTime(_expected)),
                ),
              ),
              DropdownButtonFormField<String?>(
                initialValue: _condition,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Condition before release'),
                items: [
                  const DropdownMenuItem<String?>(value: null, child: Text('Keep current equipment condition')),
                  ...conditionOptions.entries.map((e) => DropdownMenuItem<String?>(value: e.key, child: Text(e.value))),
                ],
                onChanged: (v) => setState(() => _condition = v),
              ),
            ]),
            FormSection(title: 'Accessories & notes', children: [
              TextFormField(
                controller: _accessories,
                maxLines: 2,
                decoration: const InputDecoration(labelText: 'Accessories included', alignLabelWithHint: true),
              ),
              TextFormField(
                controller: _remarks,
                maxLines: 2,
                decoration: const InputDecoration(labelText: 'Release remarks', alignLabelWithHint: true),
              ),
            ]),
            const SizedBox(height: AppSpacing.sm),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              controlAffinity: ListTileControlAffinity.leading,
              value: _verified,
              onChanged: (v) => setState(() => _verified = v ?? false),
              title: const Text('I verified the borrower identity and the equipment'),
            ),
            const SizedBox(height: AppSpacing.sm),
            FilledButton(
              key: const Key('confirm_issue'),
              onPressed: _busy ? null : _submit,
              child: _busy
                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Text('Confirm Issuance'),
            ),
          ],
        ),
      ),
    );
  }
}

class ReturnScreen extends StatefulWidget {
  const ReturnScreen({super.key, required this.borrowing});
  final Borrowing borrowing;

  @override
  State<ReturnScreen> createState() => _ReturnScreenState();
}

class _ReturnScreenState extends State<ReturnScreen> {
  final _formKey = GlobalKey<FormState>();
  final _missing = TextEditingController();
  final _damageNotes = TextEditingController();
  final _remarks = TextEditingController();
  String _condition = 'GOOD';
  bool _damage = false;
  bool _busy = false;
  Uint8List? _photo;
  String _photoName = 'return.jpg';

  @override
  void initState() {
    super.initState();
    if (conditionOptions.containsKey(widget.borrowing.conditionBefore)) {
      _condition = widget.borrowing.conditionBefore;
    }
  }

  @override
  void dispose() {
    _missing.dispose();
    _damageNotes.dispose();
    _remarks.dispose();
    super.dispose();
  }

  Future<void> _pickPhoto(ImageSource source) async {
    try {
      final file = await ImagePicker().pickImage(source: source, maxWidth: 1600, imageQuality: 80);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      setState(() {
        _photo = bytes;
        _photoName = file.name.isEmpty ? 'return.jpg' : file.name;
      });
    } catch (e) {
      if (mounted) showSnack(context, 'Unable to attach photo: $e', error: true);
    }
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _busy = true);
    try {
      await context.read<ApiClient>().processReturn(
            borrowingId: widget.borrowing.id,
            conditionOnReturn: _condition,
            missingAccessories: _missing.text.trim(),
            damageReported: _damage,
            damageNotes: _damageNotes.text.trim(),
            remarks: _remarks.text.trim(),
            photoBytes: _photo,
            photoName: _photoName,
          );
      if (!mounted) return;
      showSnack(context, 'Return recorded for ${widget.borrowing.reference}.');
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) showSnack(context, e.message, error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.borrowing;
    return Scaffold(
      appBar: AppBar(title: const Text('Process Return')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: AppSpacing.page,
          children: [
            Card(
              margin: EdgeInsets.zero,
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    InfoRow('Transaction', b.reference),
                    InfoRow('Borrower', b.borrowerName),
                    InfoRow('Equipment', '${b.equipmentName} (${b.assetCode})'),
                    InfoRow('Released as', b.conditionBeforeDisplay),
                    InfoRow('Accessories out', b.accessories),
                    InfoRow('Due', fmtDateTime(b.expectedReturnAt)),
                  ],
                ),
              ),
            ),
            FormSection(title: 'Condition on return', children: [
              DropdownButtonFormField<String>(
                key: const Key('return_condition'),
                initialValue: _condition,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Condition on return'),
                items: conditionOptions.entries
                    .map((e) => DropdownMenuItem<String>(value: e.key, child: Text(e.value)))
                    .toList(),
                onChanged: (v) => setState(() => _condition = v ?? _condition),
              ),
              TextFormField(
                controller: _missing,
                maxLines: 2,
                decoration: const InputDecoration(labelText: 'Missing accessories', alignLabelWithHint: true),
              ),
            ]),
            FormSection(title: 'Damage', children: [
              DecoratedBox(
                decoration: BoxDecoration(
                  border: Border.all(color: Theme.of(context).colorScheme.outlineVariant),
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                ),
                child: SwitchListTile(
                  title: const Text('Damage reported'),
                  value: _damage,
                  activeThumbColor: AppTheme.danger,
                  onChanged: (v) => setState(() => _damage = v),
                ),
              ),
              if (_damage)
                TextFormField(
                  key: const Key('damage_notes'),
                  controller: _damageNotes,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Damage notes (required)', alignLabelWithHint: true),
                  validator: (v) => _damage ? Validators.minLength(v, 3, 'Damage notes') : null,
                ),
            ]),
            FormSection(title: 'Remarks & photo', children: [
              TextFormField(
                controller: _remarks,
                maxLines: 2,
                decoration: const InputDecoration(labelText: 'Return remarks', alignLabelWithHint: true),
              ),
              if (_photo != null)
                ClipRRect(
                  borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                  child: Image.memory(_photo!, height: 160, fit: BoxFit.cover),
                ),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () => _pickPhoto(ImageSource.camera),
                      icon: const Icon(Icons.photo_camera_outlined),
                      label: const Text('Camera'),
                    ),
                  ),
                  const SizedBox(width: AppSpacing.md),
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () => _pickPhoto(ImageSource.gallery),
                      icon: const Icon(Icons.photo_library_outlined),
                      label: const Text('Gallery'),
                    ),
                  ),
                ],
              ),
            ]),
            const SizedBox(height: AppSpacing.xl),
            FilledButton(
              key: const Key('confirm_return'),
              onPressed: _busy ? null : _submit,
              child: _busy
                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Text('Complete Return'),
            ),
          ],
        ),
      ),
    );
  }
}
