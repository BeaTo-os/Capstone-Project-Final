import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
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
                Text('Filter equipment', style: Theme.of(ctx).textTheme.titleLarge),
                const SizedBox(height: 2),
                Text('Narrow the list by category, place or condition.',
                    style: Theme.of(ctx).textTheme.bodySmall?.copyWith(color: AppTheme.mutedOf(ctx))),
                const SizedBox(height: AppSpacing.lg),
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
          padding: const EdgeInsets.fromLTRB(AppSpacing.lg, AppSpacing.md, AppSpacing.lg, AppSpacing.xs),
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
            itemBuilder: (context, e) {
              final tone = AppTheme.tone(context, statusColor(e.status));
              final muted = AppTheme.mutedOf(context);
              return Card(
                child: InkWell(
                  onTap: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(builder: (_) => EquipmentDetailScreen(equipmentId: e.id)),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Container(
                          width: 44,
                          height: 44,
                          decoration: BoxDecoration(
                            color: tone.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Icon(Icons.precision_manufacturing_outlined, color: tone),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(e.name,
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: Theme.of(context).textTheme.titleSmall?.copyWith(fontSize: 15)),
                              const SizedBox(height: 2),
                              Text('${e.assetCode} · ${e.categoryName}',
                                  style: TextStyle(color: muted, fontSize: 13, fontWeight: FontWeight.w500)),
                              Row(
                                children: [
                                  Icon(Icons.place_outlined, size: 14, color: muted),
                                  const SizedBox(width: 3),
                                  Expanded(
                                    child: Text(e.locationName,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: TextStyle(color: muted, fontSize: 13)),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 8),
                              Wrap(
                                spacing: 6,
                                runSpacing: 6,
                                children: [
                                  StatusChip(status: e.status, label: e.statusDisplay),
                                  StatusChip(status: e.condition, label: e.conditionDisplay),
                                ],
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 8),
                        Semantics(
                          label: '${e.availableQuantity} of ${e.totalQuantity} units available',
                          excludeSemantics: true,
                          child: Column(
                            children: [
                              Text('${e.availableQuantity}/${e.totalQuantity}',
                                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                              Text('available', style: TextStyle(fontSize: 11, color: muted)),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}
