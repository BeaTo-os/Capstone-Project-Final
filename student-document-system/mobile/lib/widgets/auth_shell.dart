import "dart:math" as math;

import "package:material_ui/material_ui.dart";

import "../config/theme.dart";

/// Full-bleed themed background with a floating rounded card, shared by the
/// Log in and Sign up screens. Scrolls so tall forms fit on phones and web.
class AuthShell extends StatelessWidget {
  const AuthShell({
    super.key,
    required this.title,
    required this.subtitle,
    required this.children,
    this.onBack,
  });

  final String title;
  final String subtitle;
  final List<Widget> children;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.navy,
      body: Stack(
        children: [
          const Positioned.fill(child: CustomPaint(painter: AcademicPatternPainter())),
          SafeArea(
            child: LayoutBuilder(
              builder: (context, constraints) {
                return SingleChildScrollView(
                  child: ConstrainedBox(
                    constraints: BoxConstraints(minHeight: constraints.maxHeight),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const SizedBox(height: 56),
                        Container(
                          width: double.infinity,
                          margin: const EdgeInsets.symmetric(horizontal: 20),
                          padding: const EdgeInsets.fromLTRB(24, 28, 24, 24),
                          decoration: BoxDecoration(
                            color: AppTheme.background,
                            borderRadius: BorderRadius.circular(28),
                            boxShadow: const [
                              BoxShadow(color: Color(0x40000000), blurRadius: 28, offset: Offset(0, 14)),
                            ],
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              if (onBack != null)
                                Align(
                                  alignment: Alignment.centerLeft,
                                  child: Transform.translate(
                                    offset: const Offset(-12, -14),
                                    child: IconButton(
                                      tooltip: "Back",
                                      onPressed: onBack,
                                      icon: const Icon(Icons.arrow_back_rounded, color: AppTheme.navy),
                                    ),
                                  ),
                                ),
                              Text(
                                title,
                                textAlign: TextAlign.center,
                                style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800, color: AppTheme.navy),
                              ),
                              const SizedBox(height: 6),
                              Text(
                                subtitle,
                                textAlign: TextAlign.center,
                                style: const TextStyle(fontSize: 13.5, color: AppTheme.muted),
                              ),
                              const SizedBox(height: 22),
                              ...children,
                            ],
                          ),
                        ),
                        const SizedBox(height: 28),
                        const _BrandWordmark(),
                        const SizedBox(height: 28),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _BrandWordmark extends StatelessWidget {
  const _BrandWordmark();

  @override
  Widget build(BuildContext context) {
    return const Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Icon(Icons.folder_shared_outlined, color: AppTheme.varden, size: 30),
        SizedBox(width: 10),
        Text(
          "Student Documents",
          style: TextStyle(color: AppTheme.varden, fontSize: 20, fontWeight: FontWeight.w800, letterSpacing: 0.2),
        ),
      ],
    );
  }
}

/// Small bold label above a soft white rounded input with a leading icon.
class AuthField extends StatefulWidget {
  const AuthField({
    super.key,
    required this.label,
    required this.icon,
    this.controller,
    this.obscure = false,
    this.keyboard,
    this.maxLines = 1,
    this.validator,
    this.textInputAction,
    this.onSubmitted,
  });

  final String label;
  final IconData icon;
  final TextEditingController? controller;
  final bool obscure;
  final TextInputType? keyboard;
  final int maxLines;
  final String? Function(String?)? validator;
  final TextInputAction? textInputAction;
  final ValueChanged<String>? onSubmitted;

  @override
  State<AuthField> createState() => _AuthFieldState();
}

class _AuthFieldState extends State<AuthField> {
  late bool _hidden = widget.obscure;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _FieldLabel(widget.label),
          TextFormField(
            controller: widget.controller,
            obscureText: _hidden,
            keyboardType: widget.keyboard,
            maxLines: widget.obscure ? 1 : widget.maxLines,
            textInputAction: widget.textInputAction,
            onFieldSubmitted: widget.onSubmitted,
            validator: widget.validator,
            decoration: authInputDecoration(
              icon: widget.icon,
              suffix: widget.obscure
                  ? IconButton(
                      tooltip: _hidden ? "Show password" : "Hide password",
                      onPressed: () => setState(() => _hidden = !_hidden),
                      icon: Icon(
                        _hidden ? Icons.visibility_off_outlined : Icons.visibility_outlined,
                        color: AppTheme.muted,
                        size: 20,
                      ),
                    )
                  : null,
            ),
          ),
        ],
      ),
    );
  }
}

/// Dropdown styled like [AuthField].
class AuthDropdown<T> extends StatelessWidget {
  const AuthDropdown({
    super.key,
    required this.label,
    required this.icon,
    required this.value,
    required this.items,
    required this.onChanged,
  });

  final String label;
  final IconData icon;
  final T value;
  final List<DropdownMenuItem<T>> items;
  final ValueChanged<T?> onChanged;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _FieldLabel(label),
          DropdownButtonFormField<T>(
            initialValue: value,
            items: items,
            onChanged: onChanged,
            isExpanded: true,
            borderRadius: BorderRadius.circular(14),
            decoration: authInputDecoration(icon: icon),
          ),
        ],
      ),
    );
  }
}

class _FieldLabel extends StatelessWidget {
  const _FieldLabel(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(left: 2, bottom: 6),
      child: Text(
        text,
        style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700, color: AppTheme.navy),
      ),
    );
  }
}

InputDecoration authInputDecoration({required IconData icon, Widget? suffix}) {
  OutlineInputBorder border(Color color, [double width = 1]) => OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide(color: color, width: width),
      );
  return InputDecoration(
    filled: true,
    fillColor: Colors.white,
    prefixIcon: Icon(icon, color: AppTheme.muted, size: 20),
    suffixIcon: suffix,
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    border: border(AppTheme.border),
    enabledBorder: border(AppTheme.border),
    focusedBorder: border(AppTheme.navy, 1.4),
    errorBorder: border(AppTheme.danger),
    focusedErrorBorder: border(AppTheme.danger, 1.4),
  );
}

/// Full-width pill CTA.
class AuthPillButton extends StatelessWidget {
  const AuthPillButton({super.key, required this.label, required this.busy, required this.onPressed});

  final String label;
  final bool busy;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return FilledButton(
      onPressed: busy ? null : onPressed,
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(50),
        shape: const StadiumBorder(),
        backgroundColor: AppTheme.navy,
        foregroundColor: Colors.white,
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
      ),
      child: busy
          ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
          : Text(label),
    );
  }
}

/// "Don't have an account? Register here!" style switch link.
class AuthSwitchLink extends StatelessWidget {
  const AuthSwitchLink({super.key, required this.prompt, required this.action, required this.onTap});

  final String prompt;
  final String action;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: TextButton(
        onPressed: onTap,
        child: Text.rich(
          TextSpan(
            style: const TextStyle(fontSize: 12.5, color: AppTheme.muted),
            children: [
              TextSpan(text: "$prompt "),
              TextSpan(
                text: action,
                style: const TextStyle(fontWeight: FontWeight.w800, color: AppTheme.navy),
              ),
            ],
          ),
          textAlign: TextAlign.center,
        ),
      ),
    );
  }
}

/// Low-opacity academic line art: documents, folders, graduation caps, seals.
class AcademicPatternPainter extends CustomPainter {
  const AcademicPatternPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.white.withValues(alpha: 0.08)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.6
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    const cell = 118.0;
    final cols = (size.width / cell).ceil() + 1;
    final rows = (size.height / cell).ceil() + 1;
    for (var row = 0; row < rows; row++) {
      for (var col = 0; col < cols; col++) {
        final index = row * 3 + col * 2;
        final offsetX = (row.isOdd ? cell / 2 : 0.0) + (index % 3) * 6;
        final center = Offset(col * cell + offsetX, row * cell + 58 + (index % 4) * 4);
        canvas.save();
        canvas.translate(center.dx, center.dy);
        canvas.rotate(((index % 5) - 2) * 0.12);
        switch (index % 4) {
          case 0:
            _document(canvas, paint);
          case 1:
            _folder(canvas, paint);
          case 2:
            _gradCap(canvas, paint);
          default:
            _seal(canvas, paint);
        }
        canvas.restore();
      }
    }
  }

  void _document(Canvas canvas, Paint paint) {
    final body = RRect.fromRectAndRadius(const Rect.fromLTWH(-16, -22, 32, 44), const Radius.circular(4));
    canvas.drawRRect(body, paint);
    for (var i = 0; i < 4; i++) {
      final y = -10.0 + i * 8;
      canvas.drawLine(Offset(-9, y), Offset(i == 3 ? 2 : 9, y), paint);
    }
  }

  void _folder(Canvas canvas, Paint paint) {
    final path = Path()
      ..moveTo(-24, -14)
      ..lineTo(-8, -14)
      ..lineTo(-2, -8)
      ..lineTo(24, -8)
      ..lineTo(24, 18)
      ..lineTo(-24, 18)
      ..close();
    canvas.drawPath(path, paint);
    canvas.drawLine(const Offset(-24, -2), const Offset(24, -2), paint);
  }

  void _gradCap(Canvas canvas, Paint paint) {
    final top = Path()
      ..moveTo(0, -16)
      ..lineTo(28, -4)
      ..lineTo(0, 8)
      ..lineTo(-28, -4)
      ..close();
    canvas.drawPath(top, paint);
    final base = Path()
      ..moveTo(-15, 2)
      ..lineTo(-15, 14)
      ..quadraticBezierTo(0, 22, 15, 14)
      ..lineTo(15, 2);
    canvas.drawPath(base, paint);
    canvas.drawLine(const Offset(28, -4), const Offset(28, 12), paint);
    canvas.drawCircle(const Offset(28, 15), 2.5, paint);
  }

  void _seal(Canvas canvas, Paint paint) {
    final star = Path();
    const points = 16;
    for (var i = 0; i < points * 2; i++) {
      final radius = i.isEven ? 22.0 : 18.0;
      final angle = i * math.pi / points;
      final point = Offset(math.cos(angle) * radius, math.sin(angle) * radius - 4);
      if (i == 0) {
        star.moveTo(point.dx, point.dy);
      } else {
        star.lineTo(point.dx, point.dy);
      }
    }
    star.close();
    canvas.drawPath(star, paint);
    canvas.drawCircle(const Offset(0, -4), 11, paint);
    canvas.drawLine(const Offset(-8, 16), const Offset(-12, 32), paint);
    canvas.drawLine(const Offset(8, 16), const Offset(12, 32), paint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
