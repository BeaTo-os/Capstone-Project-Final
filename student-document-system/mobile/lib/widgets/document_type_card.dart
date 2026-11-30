import "package:material_ui/material_ui.dart";

import "../config/theme.dart";
import "../models/models.dart";

Color tintForDocumentType(DocumentType type, [int index = 0]) {
  final key = type.code.toUpperCase();
  if (key.contains("COE") || key.contains("ENROLL")) {
    return const Color(0xFFE4EBDD);
  }
  if (key.contains("COG") || key.contains("GRADE")) {
    return const Color(0xFFF5EFE2);
  }
  if (key.contains("TOR") || key.contains("TRANS")) {
    return const Color(0xFFD8C8AE);
  }
  const palette = [
    Color(0xFFE4EBDD),
    Color(0xFFF5EFE2),
    Color(0xFFD8C8AE),
    Color(0xFFE4EBDD),
  ];
  return palette[index % palette.length];
}

class DocumentTypeCard extends StatelessWidget {
  const DocumentTypeCard({
    super.key,
    required this.type,
    required this.onTap,
    this.index = 0,
  });

  final DocumentType type;
  final VoidCallback onTap;
  final int index;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: tintForDocumentType(type, index),
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 42,
                height: 42,
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.9),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Icon(Icons.description_outlined, color: AppTheme.navy),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      type.name,
                      style: const TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 14,
                        color: AppTheme.text,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      "${type.code.toUpperCase()} · ~${type.processingDays} working days",
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppTheme.muted,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: AppTheme.muted),
            ],
          ),
        ),
      ),
    );
  }
}
