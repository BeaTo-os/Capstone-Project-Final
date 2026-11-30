import 'package:material_ui/material_ui.dart';

/// UniEquip design system, shared with the web admin ("Soft Pink Minimalist").
///
/// Rules of the system:
/// * Pink is reserved for primary actions, selection and key accents. Surfaces stay white/neutral.
/// * Pink *fills* carry dark charcoal text (white on #E88EAD is only 2.4:1); pink *text and icons*
///   use the deeper [roseInk] so they stay readable (5.6:1 on white).
/// * Status colors keep their meaning (green / amber / red / blue) and are never conveyed by color alone.
/// * Every screen reads colors, type, radii and spacing from here - never hardcode them in a screen.
class AppTheme {
  // ---- Brand palette (same hex values as the web dashboard) ----
  /// Soft rose pink - button fills, highlights, selected indicators.
  static const Color primary = Color(0xFFE88EAD);

  /// Blush pink (secondary).
  static const Color blush = Color(0xFFF8BBD0);

  /// Dusty rose accent - hover/pressed, focus rings.
  static const Color rose = Color(0xFFD9799B);

  /// AA-safe pink for text, icons and links on white.
  static const Color roseInk = Color(0xFFB03E6A);

  /// Faint pink wash used for selected/hover backgrounds.
  static const Color roseTint = Color(0xFFFDEEF4);

  /// Text/icon color placed on pink fills.
  static const Color onPrimaryFill = Color(0xFF2B2830);

  /// Primary text (dark charcoal).
  static const Color ink = Color(0xFF34313A);

  /// Secondary text. The web uses #85818A for icons only; text uses this AA-safe tone.
  static const Color muted = Color(0xFF6B6670);

  // ---- Semantic status colors ----
  static const Color success = Color(0xFF15803D);
  static const Color warning = Color(0xFFB45309);
  static const Color danger = Color(0xFFC62828);
  static const Color info = Color(0xFF0369A1);

  /// Maintenance reads as a warning state, matching the web admin.
  static const Color maintenance = warning;

  // ---- Shape ----
  static const double radius = 14;
  static const double radiusSm = 10;
  static const double radiusLg = 20;

  // ---- Surfaces ----
  static const _lightBg = Color(0xFFFFF7FA);
  static const _lightBorder = Color(0xFFF0E4E9);
  static const _lightOutline = Color(0xFFCDBBC5);
  static const _darkBg = Color(0xFF1A161F);
  static const _darkSurface = Color(0xFF241F2B);
  static const _darkBorder = Color(0xFF373040);

  static const String fontFamily = 'PlusJakartaSans';

  /// Status hues are tuned for white surfaces; lift them on dark surfaces to keep 4.5:1 text contrast.
  static Color tone(BuildContext context, Color color) =>
      Theme.of(context).brightness == Brightness.dark ? Color.lerp(color, Colors.white, 0.4)! : color;

  static Color mutedOf(BuildContext context) => Theme.of(context).colorScheme.onSurfaceVariant;

  /// Pink for text/icons/links that adapts to the current brightness.
  static Color accentOf(BuildContext context) => Theme.of(context).colorScheme.primary;

  static ThemeData get light => _build(Brightness.light);
  static ThemeData get dark => _build(Brightness.dark);

  static ThemeData _build(Brightness brightness) {
    final isDark = brightness == Brightness.dark;
    final seeded = ColorScheme.fromSeed(seedColor: primary, brightness: brightness);
    final scheme = seeded.copyWith(
      primary: isDark ? const Color(0xFFF2A9C2) : roseInk,
      onPrimary: isDark ? onPrimaryFill : Colors.white,
      primaryContainer: isDark ? const Color(0xFF3E2C38) : roseTint,
      onPrimaryContainer: isDark ? const Color(0xFFFBD3E1) : roseInk,
      secondary: isDark ? blush : rose,
      onSecondary: onPrimaryFill,
      secondaryContainer: isDark ? const Color(0xFF3E2C38) : roseTint,
      onSecondaryContainer: isDark ? const Color(0xFFFBD3E1) : roseInk,
      error: isDark ? const Color(0xFFF28B82) : danger,
      surface: isDark ? _darkSurface : Colors.white,
      onSurface: isDark ? const Color(0xFFF0EBF3) : ink,
      onSurfaceVariant: isDark ? const Color(0xFFBCB5C2) : muted,
      outline: isDark ? const Color(0xFF4A4256) : _lightOutline,
      outlineVariant: isDark ? _darkBorder : _lightBorder,
      surfaceContainerLowest: isDark ? _darkBg : Colors.white,
      surfaceContainerLow: isDark ? const Color(0xFF211C28) : const Color(0xFFFFFBFD),
      surfaceContainer: isDark ? const Color(0xFF2B2533) : const Color(0xFFFDF2F6),
      surfaceContainerHigh: isDark ? const Color(0xFF332C3C) : const Color(0xFFFBE9F0),
      surfaceTint: Colors.transparent,
    );

    final base = ThemeData(
      colorScheme: scheme,
      useMaterial3: true,
      brightness: brightness,
      fontFamily: fontFamily,
    );
    final text = base.textTheme
        .copyWith(
          headlineSmall: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, letterSpacing: -0.3, height: 1.25),
          titleLarge: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, letterSpacing: -0.2, height: 1.3),
          titleMedium: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, height: 1.3),
          titleSmall: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, height: 1.3),
          bodyLarge: const TextStyle(fontSize: 16, height: 1.45),
          bodyMedium: const TextStyle(fontSize: 14, height: 1.45),
          bodySmall: const TextStyle(fontSize: 12.5, height: 1.4),
          labelLarge: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, letterSpacing: 0.1),
          labelMedium: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
          labelSmall: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600, letterSpacing: 0.2),
        )
        .apply(bodyColor: scheme.onSurface, displayColor: scheme.onSurface, fontFamily: fontFamily);

    final inputBorder = OutlineInputBorder(
      borderRadius: BorderRadius.circular(radiusSm),
      borderSide: BorderSide(color: scheme.outline),
    );
    final buttonShape = RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusSm));
    final focusColor = isDark ? scheme.primary : rose;

    return base.copyWith(
      textTheme: text,
      primaryTextTheme: text,
      scaffoldBackgroundColor: isDark ? _darkBg : _lightBg,
      iconTheme: IconThemeData(color: scheme.onSurfaceVariant, size: AppIcon.md),
      dividerTheme: DividerThemeData(color: scheme.outlineVariant, thickness: 1, space: 1),
      textSelectionTheme: TextSelectionThemeData(
        cursorColor: scheme.primary,
        selectionColor: blush.withValues(alpha: 0.5),
        selectionHandleColor: scheme.primary,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: scheme.surface,
        foregroundColor: scheme.onSurface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleSpacing: 16,
        toolbarHeight: 60,
        titleTextStyle: text.titleLarge,
        iconTheme: IconThemeData(color: scheme.onSurface, size: AppIcon.md),
        actionsIconTheme: IconThemeData(color: scheme.onSurfaceVariant, size: AppIcon.md),
        shape: Border(bottom: BorderSide(color: scheme.outlineVariant)),
      ),
      cardTheme: CardThemeData(
        color: scheme.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        margin: const EdgeInsets.symmetric(vertical: AppSpacing.sm - 2, horizontal: AppSpacing.lg),
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radius),
          side: BorderSide(color: scheme.outlineVariant),
        ),
      ),
      listTileTheme: ListTileThemeData(
        iconColor: scheme.onSurfaceVariant,
        contentPadding: const EdgeInsets.symmetric(horizontal: AppSpacing.lg),
        titleTextStyle: text.titleSmall?.copyWith(color: scheme.onSurface),
        subtitleTextStyle: text.bodyMedium?.copyWith(color: scheme.onSurfaceVariant),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius)),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: isDark ? const Color(0xFF2B2533) : Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        border: inputBorder,
        enabledBorder: inputBorder,
        disabledBorder: inputBorder.copyWith(borderSide: BorderSide(color: scheme.outlineVariant)),
        focusedBorder: inputBorder.copyWith(borderSide: BorderSide(color: focusColor, width: 2)),
        errorBorder: inputBorder.copyWith(borderSide: BorderSide(color: scheme.error)),
        focusedErrorBorder: inputBorder.copyWith(borderSide: BorderSide(color: scheme.error, width: 2)),
        labelStyle: TextStyle(color: scheme.onSurfaceVariant, fontWeight: FontWeight.w500),
        floatingLabelStyle: WidgetStateTextStyle.resolveWith(
          (states) => TextStyle(
            color: states.contains(WidgetState.error)
                ? scheme.error
                : states.contains(WidgetState.focused)
                    ? scheme.primary
                    : scheme.onSurfaceVariant,
            fontWeight: FontWeight.w600,
          ),
        ),
        hintStyle: TextStyle(color: scheme.onSurfaceVariant.withValues(alpha: 0.85)),
        helperStyle: TextStyle(color: scheme.onSurfaceVariant, fontSize: 12),
        errorStyle: TextStyle(color: scheme.error, fontSize: 12.5, fontWeight: FontWeight.w600),
        errorMaxLines: 3,
        prefixIconColor: scheme.onSurfaceVariant,
        suffixIconColor: scheme.onSurfaceVariant,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: primary,
          foregroundColor: onPrimaryFill,
          disabledBackgroundColor: scheme.onSurface.withValues(alpha: 0.12),
          disabledForegroundColor: scheme.onSurface.withValues(alpha: 0.4),
          minimumSize: const Size.fromHeight(50),
          textStyle: text.labelLarge?.copyWith(fontSize: 15),
          shape: buttonShape,
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: scheme.onSurface,
          minimumSize: const Size(64, 48),
          textStyle: text.labelLarge?.copyWith(fontSize: 15),
          side: BorderSide(color: scheme.outline),
          shape: buttonShape,
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: scheme.primary,
          minimumSize: const Size(48, 44),
          textStyle: text.labelLarge,
          shape: buttonShape,
        ),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(
          foregroundColor: scheme.onSurfaceVariant,
          minimumSize: const Size(44, 44),
        ),
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: primary,
        foregroundColor: onPrimaryFill,
        elevation: 2,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius)),
      ),
      navigationBarTheme: NavigationBarThemeData(
        height: 68,
        backgroundColor: scheme.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        shadowColor: Colors.transparent,
        indicatorColor: scheme.primaryContainer,
        indicatorShape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusLg)),
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
        iconTheme: WidgetStateProperty.resolveWith(
          (states) => IconThemeData(
            size: AppIcon.md + 2,
            color: states.contains(WidgetState.selected) ? scheme.primary : scheme.onSurfaceVariant,
          ),
        ),
        labelTextStyle: WidgetStateProperty.resolveWith(
          (states) => TextStyle(
            fontFamily: fontFamily,
            fontSize: 11,
            fontWeight: states.contains(WidgetState.selected) ? FontWeight.w700 : FontWeight.w500,
            color: states.contains(WidgetState.selected) ? scheme.primary : scheme.onSurfaceVariant,
          ),
        ),
      ),
      tabBarTheme: TabBarThemeData(
        labelColor: scheme.primary,
        unselectedLabelColor: scheme.onSurfaceVariant,
        indicatorColor: primary,
        indicatorSize: TabBarIndicatorSize.label,
        dividerColor: scheme.outlineVariant,
        labelStyle: text.labelLarge,
        unselectedLabelStyle: text.labelLarge?.copyWith(fontWeight: FontWeight.w500),
      ),
      chipTheme: base.chipTheme.copyWith(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
        side: BorderSide(color: scheme.outlineVariant),
        backgroundColor: scheme.surface,
        selectedColor: scheme.primaryContainer,
        checkmarkColor: scheme.primary,
        showCheckmark: false,
        labelStyle: text.labelLarge?.copyWith(fontWeight: FontWeight.w500, color: scheme.onSurface),
        secondaryLabelStyle: text.labelLarge?.copyWith(color: scheme.primary),
        padding: const EdgeInsets.symmetric(horizontal: 6),
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? onPrimaryFill : scheme.outline),
        trackColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? primary : scheme.outlineVariant),
        trackOutlineColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? primary : scheme.outline),
      ),
      checkboxTheme: CheckboxThemeData(
        fillColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? primary : Colors.transparent),
        checkColor: const WidgetStatePropertyAll(onPrimaryFill),
        side: BorderSide(color: scheme.outline, width: 1.5),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(5)),
      ),
      radioTheme: RadioThemeData(
        fillColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? scheme.primary : scheme.outline),
      ),
      progressIndicatorTheme:
          ProgressIndicatorThemeData(color: scheme.primary, linearTrackColor: scheme.outlineVariant),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        insetPadding: const EdgeInsets.all(AppSpacing.lg),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusSm)),
        contentTextStyle: text.bodyMedium?.copyWith(fontWeight: FontWeight.w600, color: Colors.white),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: scheme.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radiusLg),
          side: BorderSide(color: scheme.outlineVariant),
        ),
        titleTextStyle: text.titleLarge,
        contentTextStyle: text.bodyMedium?.copyWith(color: scheme.onSurfaceVariant),
        actionsPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
      ),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: scheme.surface,
        surfaceTintColor: Colors.transparent,
        modalBackgroundColor: scheme.surface,
        showDragHandle: true,
        dragHandleColor: scheme.outline,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
      ),
      popupMenuTheme: PopupMenuThemeData(
        color: scheme.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(radiusSm),
          side: BorderSide(color: scheme.outlineVariant),
        ),
      ),
      datePickerTheme: DatePickerThemeData(
        backgroundColor: scheme.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusLg)),
        headerBackgroundColor: scheme.primaryContainer,
        headerForegroundColor: scheme.primary,
        todayForegroundColor: WidgetStatePropertyAll(scheme.primary),
        todayBorder: BorderSide(color: scheme.primary),
        dayBackgroundColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? primary : Colors.transparent),
        dayForegroundColor: WidgetStateProperty.resolveWith(
            (s) => s.contains(WidgetState.selected) ? onPrimaryFill : scheme.onSurface),
      ),
      timePickerTheme: TimePickerThemeData(
        backgroundColor: scheme.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(radiusLg)),
        dialHandColor: primary,
        hourMinuteColor: WidgetStateColor.resolveWith(
            (s) => s.contains(WidgetState.selected) ? scheme.primaryContainer : scheme.surfaceContainer),
        hourMinuteTextColor: WidgetStateColor.resolveWith(
            (s) => s.contains(WidgetState.selected) ? scheme.primary : scheme.onSurface),
        dayPeriodColor: WidgetStateColor.resolveWith(
            (s) => s.contains(WidgetState.selected) ? scheme.primaryContainer : Colors.transparent),
        dayPeriodTextColor: WidgetStateColor.resolveWith(
            (s) => s.contains(WidgetState.selected) ? scheme.primary : scheme.onSurfaceVariant),
      ),
      badgeTheme: BadgeThemeData(backgroundColor: scheme.error, textColor: Colors.white),
    );
  }
}

/// 4pt spacing scale. Page gutters are [lg]; vertical rhythm between cards is [sm].
class AppSpacing {
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 12;
  static const double lg = 16;
  static const double xl = 24;
  static const double xxl = 32;

  /// Padding for scrolling pages that contain full-width [Card]s (cards add their own gutters).
  static const EdgeInsets cardList = EdgeInsets.fromLTRB(0, sm, 0, xl);

  /// Padding for scrolling pages made of forms / plain content.
  static const EdgeInsets page = EdgeInsets.fromLTRB(lg, md, lg, xl);
}

/// Icon sizes.
class AppIcon {
  static const double sm = 16;
  static const double md = 22;
  static const double lg = 28;
}
