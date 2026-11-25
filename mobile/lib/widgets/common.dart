import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../config/theme.dart';
import '../services/api_client.dart';

String fmtDateTime(DateTime? d) => d == null ? '—' : DateFormat('MMM d, y · h:mm a').format(d);
String fmtDate(DateTime? d) => d == null ? '—' : DateFormat('MMM d, y').format(d);

Color statusColor(String status) {
  switch (status) {
    case 'AVAILABLE':
    case 'APPROVED':
    case 'RETURNED':
    case 'COMPLETED':
    case 'EXCELLENT':
    case 'GOOD':
      return AppTheme.success;
    case 'PENDING':
    case 'RESERVED':
    case 'FAIR':
    case 'READY_FOR_ISSUANCE':
      return AppTheme.warning;
    case 'ISSUED':
    case 'BORROWED':
    case 'ACTIVE':
      return AppTheme.primary;
    case 'REJECTED':
    case 'CANCELLED':
    case 'OVERDUE':
    case 'DAMAGED':
    case 'INACTIVE':
      return AppTheme.danger;
    case 'UNDER_MAINTENANCE':
      return Colors.deepPurple;
    default:
      return AppTheme.muted;
  }
}

class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.status, required this.label});
  final String status;
  final String label;

  @override
  Widget build(BuildContext context) {
    final color = statusColor(status);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        label,
        style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.w600),
      ),
    );
  }
}

class LoadingView extends StatelessWidget {
  const LoadingView({super.key, this.message});
  final String? message;

  @override
  Widget build(BuildContext context) => Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const CircularProgressIndicator(),
            if (message != null) ...[const SizedBox(height: 12), Text(message!)],
          ],
        ),
      );
}

class ErrorView extends StatelessWidget {
  const ErrorView({super.key, required this.message, this.onRetry, this.isNetwork = false});
  final String message;
  final VoidCallback? onRetry;
  final bool isNetwork;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(isNetwork ? Icons.wifi_off : Icons.error_outline, size: 48, color: AppTheme.danger),
              const SizedBox(height: 12),
              Text(message, textAlign: TextAlign.center),
              if (onRetry != null) ...[
                const SizedBox(height: 16),
                OutlinedButton.icon(onPressed: onRetry, icon: const Icon(Icons.refresh), label: const Text('Retry')),
              ],
            ],
          ),
        ),
      );
}

class EmptyView extends StatelessWidget {
  const EmptyView({super.key, required this.message, this.icon = Icons.inbox_outlined});
  final String message;
  final IconData icon;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 56, color: Colors.grey),
              const SizedBox(height: 12),
              Text(message, textAlign: TextAlign.center, style: const TextStyle(color: Colors.grey)),
            ],
          ),
        ),
      );
}

void showSnack(BuildContext context, String message, {bool error = false}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(message),
      backgroundColor: error ? AppTheme.danger : AppTheme.success,
      behavior: SnackBarBehavior.floating,
    ));
}

/// Loads a single future and renders loading / error / data states with pull-to-refresh.
class AsyncBody<T> extends StatefulWidget {
  const AsyncBody({super.key, required this.loader, required this.builder});
  final Future<T> Function() loader;
  final Widget Function(BuildContext context, T data, Future<void> Function() reload) builder;

  @override
  State<AsyncBody<T>> createState() => _AsyncBodyState<T>();
}

class _AsyncBodyState<T> extends State<AsyncBody<T>> {
  T? _data;
  String? _error;
  bool _network = false;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (!mounted) return;
    setState(() {
      _loading = _data == null;
      _error = null;
    });
    try {
      final d = await widget.loader();
      if (!mounted) return;
      setState(() {
        _data = d;
        _loading = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _network = e.isNetwork;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Unexpected error: $e';
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const LoadingView();
    if (_error != null && _data == null) {
      return ErrorView(message: _error!, isNetwork: _network, onRetry: _load);
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: widget.builder(context, _data as T, _load),
    );
  }
}

/// Paginated list with search-friendly reload, empty/error states, and a Load more button.
class PagedList<T> extends StatefulWidget {
  const PagedList({
    super.key,
    required this.loader,
    required this.itemBuilder,
    required this.emptyMessage,
    this.header,
    this.emptyIcon = Icons.inbox_outlined,
  });

  final Future<PageResult<T>> Function(int page) loader;
  final Widget Function(BuildContext context, T item) itemBuilder;
  final String emptyMessage;
  final Widget? header;
  final IconData emptyIcon;

  @override
  State<PagedList<T>> createState() => PagedListState<T>();
}

class PagedListState<T> extends State<PagedList<T>> {
  final List<T> _items = [];
  int _page = 1;
  bool _hasNext = false;
  bool _loading = true;
  bool _loadingMore = false;
  String? _error;
  bool _network = false;
  int _total = 0;

  @override
  void initState() {
    super.initState();
    refresh();
  }

  Future<void> refresh() async {
    setState(() {
      _loading = _items.isEmpty;
      _error = null;
      _page = 1;
    });
    try {
      final p = await widget.loader(1);
      if (!mounted) return;
      setState(() {
        _items
          ..clear()
          ..addAll(p.items);
        _hasNext = p.hasNext;
        _total = p.count;
        _loading = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.message;
        _network = e.isNetwork;
        _loading = false;
      });
    }
  }

  Future<void> _more() async {
    setState(() => _loadingMore = true);
    try {
      final p = await widget.loader(_page + 1);
      if (!mounted) return;
      setState(() {
        _page += 1;
        _items.addAll(p.items);
        _hasNext = p.hasNext;
        _loadingMore = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _loadingMore = false);
      showSnack(context, e.message, error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const LoadingView();
    if (_error != null && _items.isEmpty) {
      return ErrorView(message: _error!, isNetwork: _network, onRetry: refresh);
    }
    return RefreshIndicator(
      onRefresh: refresh,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          if (widget.header != null) widget.header!,
          if (_items.isEmpty)
            SizedBox(height: 320, child: EmptyView(message: widget.emptyMessage, icon: widget.emptyIcon))
          else ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 0),
              child: Text('$_total record(s)', style: const TextStyle(color: Colors.grey, fontSize: 12)),
            ),
            for (final item in _items) widget.itemBuilder(context, item),
            if (_hasNext)
              Padding(
                padding: const EdgeInsets.all(12),
                child: OutlinedButton(
                  onPressed: _loadingMore ? null : _more,
                  child: _loadingMore
                      ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Text('Load more'),
                ),
              ),
          ],
        ],
      ),
    );
  }
}

class InfoRow extends StatelessWidget {
  const InfoRow(this.label, this.value, {super.key});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(width: 120, child: Text(label, style: const TextStyle(color: Colors.grey, fontSize: 13))),
            Expanded(child: Text(value.isEmpty ? '—' : value, style: const TextStyle(fontSize: 14))),
          ],
        ),
      );
}

class Validators {
  static String? required(String? v, [String field = 'This field']) =>
      (v == null || v.trim().isEmpty) ? '$field is required' : null;

  static String? minLength(String? v, int n, [String field = 'This field']) {
    if (v == null || v.trim().length < n) return '$field must be at least $n characters';
    return null;
  }

  static String? positiveInt(String? v, {int? max}) {
    final n = int.tryParse((v ?? '').trim());
    if (n == null || n < 1) return 'Enter a whole number of at least 1';
    if (max != null && n > max) return 'Maximum is $max';
    return null;
  }
}
