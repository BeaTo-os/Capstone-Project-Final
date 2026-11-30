import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../models/models.dart';
import '../services/api_client.dart';
import '../widgets/common.dart';
import 'equipment_detail_screen.dart';

class EquipmentCatalogScreen extends StatefulWidget {
  const EquipmentCatalogScreen({super.key});

  @override
  State<EquipmentCatalogScreen> createState() => _EquipmentCatalogScreenState();
}

class _EquipmentCatalogScreenState extends State<EquipmentCatalogScreen> {
  final _search = TextEditingController();
  final _listKey = GlobalKey<PagedListState<Equipment>>();
  String _query = '';
  int? _category;
  int? _location;
  String? _condition;
  bool _availableOnly = false;
  List<NamedOption> _categories = [];
  List<NamedOption> _locations = [];

  static const _conditions = {
    'EXCELLENT': 'Excellent',
    'GOOD': 'Good',
    'FAIR': 'Fair',
    'DAMAGED': 'Damaged',
    'UNDER_MAINTENANCE': 'Under Maintenance',
  };

  @override
  void initState() {
    super.initState();
    _loadFilters();
  }

  Future<void> _loadFilters() async {
    final api = context.read<ApiClient>();
    try {
      final c = await api.categories();
      final l = await api.locations();
      if (mounted) {
        setState(() {
          _categories = c;
          _locations = l;
        });
      }
    } catch (_) {
      // Filters are optional; the list itself reports connectivity errors.
    }
  }

  void _apply() => _listKey.currentState?.refresh();

  int get _activeFilters =>
      [_category, _location, _condition].where((e) => e != null).length + (_availableOnly ? 1 : 0);

  Future<void> _openFilters() async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheet) => Padding(
          padding: EdgeInsets.fromLTRB(20, 4, 20, MediaQuery.of(ctx).viewInsets.bottom + 20),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('Filter equipment', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                const SizedBox(height: 14),
                DropdownButtonFormField<int?>(
                  initialValue: _category,
                  decoration: const InputDecoration(labelText: 'Category'),
                  items: [
                    const DropdownMenuItem<int?>(value: null, child: Text('All categories')),
                    ..._categories.map((c) => DropdownMenuItem<int?>(value: c.id, child: Text(c.name, overflow: TextOverflow.ellipsis))),
                  ],
                  isExpanded: true,
                  onChanged: (v) => setSheet(() => _category = v),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<int?>(
                  initialValue: _location,
                  decoration: const InputDecoration(labelText: 'Location / Laboratory'),
                  items: [
                    const DropdownMenuItem<int?>(value: null, child: Text('All locations')),
                    ..._locations.map((c) => DropdownMenuItem<int?>(value: c.id, child: Text(c.name, overflow: TextOverflow.ellipsis))),
                  ],
                  isExpanded: true,
                  onChanged: (v) => setSheet(() => _location = v),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String?>(
                  initialValue: _condition,
                  decoration: const InputDecoration(labelText: 'Condition'),
                  items: [
                    const DropdownMenuItem<String?>(value: null, child: Text('Any condition')),
                    ..._conditions.entries.map((e) => DropdownMenuItem<String?>(value: e.key, child: Text(e.value))),
                  ],
                  isExpanded: true,
                  onChanged: (v) => setSheet(() => _condition = v),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Available now only'),
                  value: _availableOnly,
                  onChanged: (v) => setSheet(() => _availableOnly = v),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () {
                          setSheet(() {
                            _category = null;
                            _location = null;
                            _condition = null;
                            _availableOnly = false;
                          });
                        },
                        child: const Text('Reset'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: FilledButton(
                        onPressed: () => Navigator.pop(ctx),
                        child: const Text('Apply'),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
    if (mounted) {
      setState(() {});
      _apply();
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 4),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  key: const Key('equipment_search'),
                  controller: _search,
                  textInputAction: TextInputAction.search,
                  decoration: InputDecoration(
                    hintText: 'Search name, asset code, serial, brand…',
                    prefixIcon: const Icon(Icons.search),
                    suffixIcon: _query.isEmpty
                        ? null
                        : IconButton(
                            icon: const Icon(Icons.clear),
                            onPressed: () {
                              _search.clear();
                              _query = '';
                              setState(() {});
                              _apply();
                            },
                          ),
                  ),
                  onChanged: (v) => setState(() => _query = v),
                  onSubmitted: (_) => _apply(),
                ),
              ),
              const SizedBox(width: 8),
              Badge(
                isLabelVisible: _activeFilters > 0,
                label: Text('$_activeFilters'),
                child: IconButton.filledTonal(
                  tooltip: 'Filters',
                  onPressed: _openFilters,
                  icon: const Icon(Icons.tune),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: PagedList<Equipment>(
            key: _listKey,
            emptyMessage: 'No equipment matches your search or filters.',
            emptyIcon: Icons.search_off,
            loader: (page) => api.equipment(
              search: _query.trim(),
              category: _category,
              location: _location,
              condition: _condition,
              availableOnly: _availableOnly,
              page: page,
            ),
            itemBuilder: (context, e) => Card(
              child: ListTile(
                contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                leading: CircleAvatar(
                  backgroundColor: statusColor(e.status).withValues(alpha: 0.12),
                  child: Icon(Icons.devices_other, color: statusColor(e.status)),
                ),
                title: Text(e.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Padding(
                  padding: const EdgeInsets.only(top: 4),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('${e.assetCode} · ${e.categoryName}'),
                      Text(e.locationName, style: const TextStyle(color: Colors.grey, fontSize: 12)),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        runSpacing: 4,
                        children: [
                          StatusChip(status: e.status, label: e.statusDisplay),
                          StatusChip(status: e.condition, label: e.conditionDisplay),
                        ],
                      ),
                    ],
                  ),
                ),
                trailing: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text('${e.availableQuantity}/${e.totalQuantity}',
                        style: const TextStyle(fontWeight: FontWeight.bold)),
                    const Text('units', style: TextStyle(fontSize: 11, color: Colors.grey)),
                  ],
                ),
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(builder: (_) => EquipmentDetailScreen(equipmentId: e.id)),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
