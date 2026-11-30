import "package:material_ui/material_ui.dart";

import "../models/models.dart";

class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.status});

  final String status;

  Color get _color {
    switch (status) {
      case "submitted":
        return const Color(0xFF1565C0);
      case "under_verification":
        return const Color(0xFF6A1B9A);
      case "for_processing":
        return const Color(0xFFEF6C00);
      case "ready_for_release":
        return const Color(0xFF2E7D32);
      case "released":
        return const Color(0xFF00695C);
      case "rejected":
        return const Color(0xFFC62828);
      default:
        return Colors.blueGrey;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Chip(
      label: Text(statusLabel(status)),
      backgroundColor: _color.withValues(alpha: 0.12),
      labelStyle: TextStyle(color: _color, fontWeight: FontWeight.w600),
      side: BorderSide(color: _color.withValues(alpha: 0.3)),
      visualDensity: VisualDensity.compact,
    );
  }
}
