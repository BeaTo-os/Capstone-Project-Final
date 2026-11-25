import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../models/models.dart';
import '../providers/auth_provider.dart';
import '../services/api_client.dart';
import '../widgets/common.dart';
import 'borrowing_screens.dart';
import 'reservation_screens.dart';

class EquipmentDetailScreen extends StatelessWidget {
  const EquipmentDetailScreen({super.key, this.equipmentId, this.preloaded});

  final int? equipmentId;

  /// Equipment already resolved (for example by a QR lookup).
  final Equipment? preloaded;

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    final user = context.read<AuthProvider>().user!;
    return Scaffold(
      appBar: AppBar(title: const Text('Equipment Details')),
      body: AsyncBody<Equipment>(
        loader: () async {
          final base = preloaded ?? await api.equipmentDetail(equipmentId!);
          if (user.isStaff) {
            // Staff lookup also returns active borrowings and upcoming reservations.
            try {
              return await api.qrLookup(base.assetCode);
            } on ApiException {
              return base;
            }
          }
          return base;
        },
        builder: (context, e, reload) => ListView(
          padding: const EdgeInsets.all(12),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (e.image != null && e.image!.isNotEmpty)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(10),
                          child: Image.network(
                            api.absoluteMedia(e.image),
                            height: 180,
                            width: double.infinity,
                            fit: BoxFit.cover,
                            errorBuilder: (_, _, _) => const SizedBox.shrink(),
                          ),
                        ),
                      ),
                    Text(e.name, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 4),
                    Text(e.assetCode, style: const TextStyle(color: Colors.grey)),
                    const SizedBox(height: 10),
                    Wrap(spacing: 8, runSpacing: 6, children: [
                      StatusChip(status: e.status, label: e.statusDisplay),
                      StatusChip(status: e.condition, label: e.conditionDisplay),
                    ]),
                    const Divider(height: 28),
                    InfoRow('Category', e.categoryName),
                    InfoRow('Brand / Model', [e.brand, e.model].where((s) => s.isNotEmpty).join(' / ')),
                    InfoRow('Serial No.', e.serialNumber),
                    InfoRow('Location', e.locationLabel),
                    InfoRow('Units', '${e.availableQuantity} available of ${e.totalQuantity}'),
                    InfoRow('QR ID', e.qrIdentifier),
                    if (e.description.isNotEmpty) InfoRow('Description', e.description),
                  ],
                ),
              ),
            ),
            if (user.isBorrower || user.isStaff)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                child: FilledButton.icon(
                  key: const Key('reserve_button'),
                  onPressed: e.isReservable
                      ? () async {
                          final created = await Navigator.of(context).push<bool>(
                            MaterialPageRoute(builder: (_) => ReservationFormScreen(equipment: e)),
                          );
                          if (created == true) await reload();
                        }
                      : null,
                  icon: const Icon(Icons.event_available),
                  label: Text(e.isReservable ? 'Check Availability & Reserve' : 'Not available for reservation'),
                ),
              ),
            if (user.isStaff) ..._staffSections(context, e, reload),
          ],
        ),
      ),
    );
  }

  List<Widget> _staffSections(BuildContext context, Equipment e, Future<void> Function() reload) {
    return [
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Active borrowings', style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              if (e.activeBorrowings.isEmpty)
                const Text('No active borrowings.', style: TextStyle(color: Colors.grey)),
              for (final b in e.activeBorrowings)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('${b['transaction_reference']} · ${b['borrower__first_name']} ${b['borrower__last_name']}'),
                  subtitle: Text('Status ${b['status']}'),
                  trailing: TextButton(
                    onPressed: () async {
                      final changed = await Navigator.of(context).push<bool>(
                        MaterialPageRoute(builder: (_) => BorrowingDetailScreen(borrowingId: b['id'] as int)),
                      );
                      if (changed == true) await reload();
                    },
                    child: const Text('Open'),
                  ),
                ),
            ],
          ),
        ),
      ),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Upcoming / pending reservations', style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              if (e.upcomingReservations.isEmpty)
                const Text('No reservations on hold.', style: TextStyle(color: Colors.grey)),
              for (final r in e.upcomingReservations)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('${r['reference_number']} · ${r['borrower__first_name']} ${r['borrower__last_name']}'),
                  subtitle: Text('${r['status']}'),
                  trailing: TextButton(
                    onPressed: () async {
                      final changed = await Navigator.of(context).push<bool>(
                        MaterialPageRoute(builder: (_) => ReservationDetailScreen(reservationId: r['id'] as int)),
                      );
                      if (changed == true) await reload();
                    },
                    child: const Text('Open'),
                  ),
                ),
            ],
          ),
        ),
      ),
    ];
  }
}
