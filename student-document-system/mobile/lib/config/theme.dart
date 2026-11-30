import "package:material_ui/material_ui.dart";

/// Editorial Botanical palette: Deep Forest, Wine Burgundy, Antique Gold,
/// Warm Parchment cream.
class AppTheme {
  static const Color navy = Color(0xFF103324); // Deep Forest (primary brand)
  static const Color marble = Color(0xFFC5A467); // Antique Gold (accent / dividers)
  static const Color varden = Color(0xFFF5EFE2);
  static const Color crimson = Color(0xFF4A182C); // Wine Burgundy (active / headers)
  static const Color gochujang = Color(0xFF36101F);
  static const Color background = Color(0xFFF5EFE2);
  static const Color surface = Color(0xFFFAF6EE);
  static const Color border = Color(0xFFD8C8AE);
  static const Color muted = Color(0xFF6B6354);
  static const Color text = Color(0xFF23291F);
  static const Color emerald = Color(0xFF103324);
  static const Color amber = Color(0xFFB7791F);
  static const Color danger = Color(0xFFC8624F);
  static const double cardRadius = 18;

  /// Alias kept for older call sites.
  static const Color primary = navy;
  static const Color primaryDark = Color(0xFF0B2418);

  static ThemeData light() {
    final scheme = ColorScheme.fromSeed(
      seedColor: navy,
      brightness: Brightness.light,
      primary: navy,
      surface: surface,
    ).copyWith(surfaceTint: Colors.transparent);
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: background,
      appBarTheme: const AppBarTheme(
        backgroundColor: background,
        foregroundColor: text,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(cardRadius)),
      ),
      chipTheme: ChipThemeData(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
        side: const BorderSide(color: border),
        backgroundColor: surface,
        selectedColor: crimson,
        checkmarkColor: Colors.white,
        secondaryLabelStyle: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: navy, width: 1.4),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: navy,
          foregroundColor: Colors.white,
          minimumSize: const Size.fromHeight(48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: navy,
          minimumSize: const Size.fromHeight(48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        ),
      ),
      navigationBarTheme: const NavigationBarThemeData(
        backgroundColor: surface,
        indicatorColor: Color(0xFFE4EBDD),
        elevation: 0,
      ),
    );
  }
}
