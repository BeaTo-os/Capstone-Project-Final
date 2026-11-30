import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../config/theme.dart';
import '../services/api_client.dart';

String fmtDateTime(DateTime? d) => d == null ? '—' : DateFormat('MMM d, y · h:mm a').format(d);
String fmtDate(DateTime? d) => d == null ? '—' : DateFormat('MMM d, y').format(d);

/// Maps a backend status/condition code to its semantic color.
/// Green = healthy/complete, amber = needs attention, red = problem, pink = in progress, grey = closed.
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
      return AppTheme.roseInk;
    case 'REJECTED':
    case 'OVERDUE':
    case 'DAMAGED':
      return AppTheme.danger;
    case 'UNDER_MAINTENANCE':
      return AppTheme.maintenance;
    default:
      return AppTheme.muted;
  }
}

/// Pill with a leading dot so status never relies on color alone.
class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.status, required this.label});
  final String status;
  final String label;

  @override
  Widget build(BuildContext context) {
    final color = AppTheme.tone(context, statusColor(status));
    final hollow = status == 'INACTIVE' || status == 'CANCELLED';
    return Semantics(
      label: 'Status: $label',
      excludeSemantics: true,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: color.withValues(alpha: 0.28)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 6,
              height: 6,
              decoration: BoxDecoration(
                color: hollow ? Colors.transparent : color,
                shape: BoxShape.circle,
                border: hollow ? Border.all(color: color, width: 1.5) : null,
              ),
            ),
            const SizedBox(width: 6),
            Flexible(
              child: Text(label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.w700, height: 1.1)),
            ),
          ],
        ),
      ),
    );
  }
}

/// App mark used on the splash, login, and profile screens (flat pink tile, charcoal glyph).
class BrandMark extends StatelessWidget {
  const BrandMark({super.key, this.size = 56});
  final double size;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(size * 0.28),
          color: AppTheme.primary,
          boxShadow: [
            BoxShadow(color: AppTheme.primary.withValues(alpha: 0.25), blurRadius: 12, offset: const Offset(0, 4)),
          ],
        ),
        child: Icon(Icons.precision_manufacturing_outlined, color: AppTheme.onPrimaryFill, size: size * 0.52),
      );
}

class SplashView extends StatelessWidget {
  const SplashView({super.key});

  @override
  Widget build(BuildContext context) => Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const BrandMark(size: 72),
            const SizedBox(height: 20),
            Text('UniEquip', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 24),
            const SizedBox(width: 28, height: 28, child: CircularProgressIndicator(strokeWidth: 3)),
          ],
        ),
      );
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
            if (message != null) ...[
              const SizedBox(height: 12),
              Text(message!, style: TextStyle(color: AppTheme.mutedOf(context))),
            ],
          ],
        ),
      );
}

/// Round pink-tinted icon badge used by empty and error states.
class _StateIllustration extends StatelessWidget {
  const _StateIllustration({required this.icon, required this.color});
  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) => Container(
        width: 72,
        height: 72,
        decoration: BoxDecoration(color: color.withValues(alpha: 0.1), shape: BoxShape.circle),
        child: Icon(icon, size: 34, color: color),
      );
}

class ErrorView extends StatelessWidget {
  const ErrorView({super.key, required this.message, this.onRetry, this.isNetwork = false});
  final String message;
  final VoidCallback? onRetry;
  final bool isNetwork;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(AppSpacing.xxl),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            _StateIllustration(
              icon: isNetwork ? Icons.wifi_off_rounded : Icons.error_outline_rounded,
              color: theme.colorScheme.error,
            ),
            const SizedBox(height: 16),
            Text(isNetwork ? 'Can\'t reach the server' : 'Something went wrong',
                style: theme.textTheme.titleMedium, textAlign: TextAlign.center),
            const SizedBox(height: 6),
            Text(message, textAlign: TextAlign.center, style: TextStyle(color: AppTheme.mutedOf(context))),
            if (onRetry != null) ...[
              const SizedBox(height: 20),
              OutlinedButton.icon(onPressed: onRetry, icon: const Icon(Icons.refresh), label: const Text('Try again')),
            ],
          ],
        ),
      ),
    );
  }
}

class EmptyView extends StatelessWidget {
  const EmptyView({
    super.key,
    required this.message,
    this.icon = Icons.inbox_outlined,
    this.actionLabel,
    this.onAction,
  });
  final String message;
  final IconData icon;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xxl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              _StateIllustration(icon: icon, color: Theme.of(context).colorScheme.primary),
              const SizedBox(height: 16),
              Text(message,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: AppTheme.mutedOf(context))),
              if (actionLabel != null && onAction != null) ...[
                const SizedBox(height: 16),
                OutlinedButton(onPressed: onAction, child: Text(actionLabel!)),
              ],
            ],
          ),
        ),
      );
}

void showSnack(BuildContext context, String message, {bool error = false}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Row(
        children: [
          Icon(error ? Icons.error_outline : Icons.check_circle_outline, color: Colors.white, size: 20),
          const SizedBox(width: 10),
          Expanded(child: Text(message)),
        ],
      ),
      backgroundColor: error ? AppTheme.danger : AppTheme.success,
    ));
}

/// Standard confirmation dialog. Returns true when the user confirms.
Future<bool> confirmDialog(
  BuildContext context, {
  required String title,
  required String message,
  String confirmLabel = 'Confirm',
  bool destructive = false,
}) async {
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text(title),
      content: Text(message),
      actions: [
        TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
        FilledButton(
          style: FilledButton.styleFrom(
            minimumSize: const Size(110, 44),
            backgroundColor: destructive ? AppTheme.danger : AppTheme.primary,
            foregroundColor: destructive ? Colors.white : AppTheme.onPrimaryFill,
          ),
          onPressed: () => Navigator.pop(ctx, true),
          child: Text(confirmLabel),
        ),
      ],
    ),
  );
  return ok == true;
}

/// Tinted inline message (info / success / warning / error) with an icon.
class InlineBanner extends StatelessWidget {
  const InlineBanner({
    super.key,
    required this.icon,
    required this.color,
    required this.text,
    this.textKey,
    this.title,
    this.live = true,
  });
  final IconData icon;
  final Color color;
  final String text;
  final String? title;
  final Key? textKey;
  final bool live;

  @override
  Widget build(BuildContext context) {
    final c = AppTheme.tone(context, color);
    final body = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (title != null)
          Text(title!, style: TextStyle(color: c, fontWeight: FontWeight.w700, fontSize: 14)),
        Text(text, key: textKey, style: TextStyle(color: c, fontWeight: FontWeight.w600, fontSize: 13.5)),
      ],
    );
    return Container(
      padding: const EdgeInsets.all(AppSpacing.md),
      decoration: BoxDecoration(
        color: c.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(AppTheme.radiusSm),
        border: Border.all(color: c.withValues(alpha: 0.3)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: c, size: 20),
          const SizedBox(width: 10),
          Expanded(child: live ? Semantics(liveRegion: true, child: body) : body),
        ],
      ),
    );
  }
}

/// Compact metric tile for dashboards. Tappable when [onTap] is set.
class KpiTile extends StatelessWidget {
  const KpiTile({
    super.key,
    required this.label,
    required this.value,
    required this.icon,
    required this.color,
    this.onTap,
  });

  final String label;
  final String value;
  final IconData icon;
  final Color color;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final c = AppTheme.tone(context, color);
    return Card(
      margin: EdgeInsets.zero,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 10),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 34,
                height: 34,
                decoration: BoxDecoration(color: c.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(10)),
                child: Icon(icon, color: c, size: AppIcon.md - 2),
              ),
              const SizedBox(height: 10),
              Text(value,
                  style: theme.textTheme.headlineSmall?.copyWith(
                    fontFeatures: const [FontFeature.tabularFigures()],
                  )),
              const SizedBox(height: 2),
              Text(label,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodySmall?.copyWith(color: AppTheme.mutedOf(context), fontWeight: FontWeight.w600)),
            ],
          ),
        ),
      ),
    );
  }
}

/// Card with a title row and optional trailing action.
class SectionCard extends StatelessWidget {
  const SectionCard({
    super.key,
    required this.title,
    required this.children,
    this.icon,
    this.actionLabel,
    this.onAction,
  });

  final String title;
  final IconData? icon;
  final List<Widget> children;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 10, 6, 2),
              child: Row(
                children: [
                  if (icon != null) ...[
                    Icon(icon, size: 20, color: theme.colorScheme.primary),
                    const SizedBox(width: 8),
                  ],
                  Expanded(child: Text(title, style: theme.textTheme.titleMedium)),
                  if (actionLabel != null && onAction != null)
                    TextButton(onPressed: onAction, child: Text(actionLabel!)),
                ],
              ),
            ),
            ...children,
          ],
        ),
      ),
    );
  }
}

/// Groups related form fields under a small heading (mirrors the web form sections).
class FormSection extends StatelessWidget {
  const FormSection({super.key, required this.title, required this.children, this.hint});
  final String title;
  final String? hint;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: AppSpacing.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(title, style: theme.textTheme.titleSmall),
          if (hint != null) ...[
            const SizedBox(height: 2),
            Text(hint!, style: theme.textTheme.bodySmall?.copyWith(color: AppTheme.mutedOf(context))),
          ],
          const SizedBox(height: AppSpacing.md),
          for (var i = 0; i < children.length; i++) ...[
            if (i > 0) const SizedBox(height: AppSpacing.md),
            children[i],
          ],
        ],
      ),
    );
  }
}

/// One line of secondary info with a leading icon (used inside [RecordCard]).
class MetaLine extends StatelessWidget {
  const MetaLine(this.icon, this.text, {super.key, this.color, this.bold = false});
  final IconData icon;
  final String text;
  final Color? color;
  final bool bold;

  @override
  Widget build(BuildContext context) {
    final c = color ?? AppTheme.mutedOf(context);
    return Padding(
      padding: const EdgeInsets.only(top: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 1),
            child: Icon(icon, size: AppIcon.sm, color: c),
          ),
          const SizedBox(width: 6),
          Expanded(
            child: Text(text,
                style: TextStyle(fontSize: 13, color: c, fontWeight: bold ? FontWeight.w700 : FontWeight.w500)),
          ),
        ],
      ),
    );
  }
}

/// Mobile replacement for a table row: reference + status on top, title, then meta lines.
class RecordCard extends StatelessWidget {
  const RecordCard({
    super.key,
    required this.reference,
    required this.status,
    required this.title,
    required this.meta,
    this.onTap,
  });
  final String reference;
  final Widget status;
  final String title;
  final List<Widget> meta;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(reference,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: theme.textTheme.labelMedium?.copyWith(
                            color: theme.colorScheme.primary, fontWeight: FontWeight.w700, letterSpacing: 0.3)),
                  ),
                  status,
                ],
              ),
              const SizedBox(height: 6),
              Text(title, maxLines: 2, overflow: TextOverflow.ellipsis, style: theme.textTheme.titleSmall?.copyWith(fontSize: 15)),
              const SizedBox(height: 4),
              ...meta,
            ],
          ),
        ),
      ),
    );
  }
}

/// Title block at the top of a detail screen: reference + status chip.
class DetailHeader extends StatelessWidget {
  const DetailHeader({super.key, required this.title, required this.status, this.subtitle});
  final String title;
  final String? subtitle;
  final Widget status;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: theme.textTheme.titleLarge),
              if (subtitle != null)
                Text(subtitle!, style: theme.textTheme.bodySmall?.copyWith(color: AppTheme.mutedOf(context))),
            ],
          ),
        ),
        const SizedBox(width: 8),
        status,
      ],
    );
  }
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
        padding: const EdgeInsets.only(bottom: AppSpacing.xl),
        children: [
          if (widget.header != null) widget.header!,
          if (_items.isEmpty)
            SizedBox(height: 360, child: EmptyView(message: widget.emptyMessage, icon: widget.emptyIcon))
          else ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(AppSpacing.lg, 4, AppSpacing.lg, 2),
              child: Text(
                '$_total ${_total == 1 ? 'record' : 'records'}',
                style: Theme.of(context).textTheme.labelMedium?.copyWith(color: AppTheme.mutedOf(context)),
              ),
            ),
            for (final item in _items) widget.itemBuilder(context, item),
            if (_hasNext)
              Padding(
                padding: const EdgeInsets.all(AppSpacing.lg),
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

/// Label / value pair for detail cards. The label sits above on narrow widths so long values never squeeze.
class InfoRow extends StatelessWidget {
  const InfoRow(this.label, this.value, {super.key});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: LayoutBuilder(builder: (context, c) {
          final labelWidget = Text(label,
              style: TextStyle(color: AppTheme.mutedOf(context), fontSize: 12.5, fontWeight: FontWeight.w600));
          final valueWidget = SelectableText(value.trim().isEmpty ? '—' : value,
              style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500, height: 1.35));
          if (c.maxWidth < 300) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [labelWidget, const SizedBox(height: 2), valueWidget],
            );
          }
          return Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(width: 118, child: labelWidget),
              Expanded(child: valueWidget),
            ],
          );
        }),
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
