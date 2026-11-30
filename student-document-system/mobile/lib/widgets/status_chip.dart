import "package:material_ui/material_ui.dart";

import "../models/models.dart";

class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.status});

  final String status;

  /// Editorial Botanical: (background, text, border) per workflow status.
  (Color, Color, Color) get _colors {
    switch (status) {
      case "submitted": // muted stone
        return (const Color(0xFFE7E3D8), const Color(0xFF5C5647), const Color(0xFFC9C3B1));
      case "under_verification": // warm ochre (light)
        return (const Color(0xFFF6E6BF), const Color(0xFF7A5410), const Color(0xFFE3C985));
      case "for_processing": // warm ochre / amber
        return (const Color(0xFFE2B85C), const Color(0xFF4A3208), const Color(0xFFC9993A));
      case "ready_for_release": // forest tint with forest outline
        return (const Color(0xFFDFE9D9), const Color(0xFF103324), const Color(0xFF4F7A58));
      case "released": // forest green
        return (const Color(0xFF103324), const Color(0xFFF5EFE2), const Color(0xFF103324));
      case "rejected":
      case "returned": // soft coral
        return (const Color(0xFFF6CDC3), const Color(0xFF7D2A1B), const Color(0xFFE59B8B));
      default:
        return (const Color(0xFFD8C8AE), const Color(0xFF103324), const Color(0xFFD8C8AE));
    }
  }

  @override
  Widget build(BuildContext context) {
    final (background, foreground, border) = _colors;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: border),
      ),
      child: Text(
        statusLabel(status),
        style: TextStyle(color: foreground, fontWeight: FontWeight.w700, fontSize: 11),
      ),
    );
  }
}
