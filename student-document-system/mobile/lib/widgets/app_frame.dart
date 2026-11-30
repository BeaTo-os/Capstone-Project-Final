import "package:material_ui/material_ui.dart";

import "../config/theme.dart";

/// Keeps mobile layouts readable in wide Chrome windows during web testing.
class AppFrame extends StatelessWidget {
  const AppFrame({super.key, required this.child, this.maxWidth = 480});

  final Widget child;
  final double maxWidth;

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: const Color(0xFFEFE4CC),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: maxWidth),
          child: ColoredBox(
            color: AppTheme.background,
            child: child,
          ),
        ),
      ),
    );
  }
}
