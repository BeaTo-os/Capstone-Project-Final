import "package:material_ui/material_ui.dart";
import "package:provider/provider.dart";

import "../config/theme.dart";
import "../services/auth_controller.dart";

/// Centered white card confirmation shown before logging out.
Future<void> confirmAndLogout(BuildContext context) async {
  final confirmed = await showGeneralDialog<bool>(
    context: context,
    barrierDismissible: true,
    barrierLabel: "Dismiss",
    barrierColor: Colors.black54,
    transitionDuration: const Duration(milliseconds: 220),
    pageBuilder: (dialogContext, _, _) => const _LogoutAlert(),
    transitionBuilder: (context, animation, _, child) {
      final curved = CurvedAnimation(parent: animation, curve: Curves.easeOutBack);
      return FadeTransition(
        opacity: animation,
        child: ScaleTransition(scale: Tween<double>(begin: 0.85, end: 1).animate(curved), child: child),
      );
    },
  );
  if (confirmed != true || !context.mounted) {
    return;
  }
  await context.read<AuthController>().logout();
}

class _LogoutAlert extends StatelessWidget {
  const _LogoutAlert();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Material(
        color: Colors.transparent,
        child: Container(
          width: 330,
          margin: const EdgeInsets.symmetric(horizontal: 24),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(24),
            boxShadow: const [BoxShadow(color: Color(0x40000000), blurRadius: 30, offset: Offset(0, 12))],
          ),
          child: Stack(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(26, 34, 26, 20),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const SizedBox(
                      width: 176,
                      height: 132,
                      child: CustomPaint(painter: _LogoutIllustrationPainter()),
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      "Are you sure you want to log out?",
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: AppTheme.text, height: 1.25),
                    ),
                    const SizedBox(height: 10),
                    const Text(
                      "You will need to sign in again to access the Records Office.",
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 13.5, color: Color(0xFF6B6354), height: 1.4),
                    ),
                    const SizedBox(height: 24),
                    OutlinedButton(
                      onPressed: () => Navigator.of(context).pop(true),
                      style: OutlinedButton.styleFrom(
                        minimumSize: const Size(190, 46),
                        foregroundColor: AppTheme.navy,
                        side: const BorderSide(color: AppTheme.navy, width: 1.5),
                        shape: const StadiumBorder(),
                        textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
                      ),
                      child: const Text("Yes, log out"),
                    ),
                    const SizedBox(height: 6),
                    TextButton(
                      onPressed: () => Navigator.of(context).pop(false),
                      style: TextButton.styleFrom(
                        foregroundColor: AppTheme.navy,
                        textStyle: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
                      ),
                      child: const Text("Cancel"),
                    ),
                  ],
                ),
              ),
              Positioned(
                top: 6,
                right: 6,
                child: IconButton(
                  tooltip: "Close",
                  onPressed: () => Navigator.of(context).pop(false),
                  icon: const Icon(Icons.close, color: AppTheme.navy, size: 26),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Pastel mint cloud with an outlined open-door / sign-out icon in deep navy.
class _LogoutIllustrationPainter extends CustomPainter {
  const _LogoutIllustrationPainter();

  @override
  void paint(Canvas canvas, Size size) {
    // Design space 160 x 120.
    final scale = size.width / 160;
    canvas.save();
    canvas.scale(scale, scale);

    // Mint cloud.
    final cloud = Paint()..color = const Color(0xFFE4EBDD);
    final base = RRect.fromRectAndRadius(const Rect.fromLTWH(10, 56, 150, 30), const Radius.circular(15));
    canvas.drawRRect(base, cloud);
    canvas.drawCircle(const Offset(52, 58), 24, cloud);
    canvas.drawCircle(const Offset(92, 44), 30, cloud);
    canvas.drawCircle(const Offset(132, 64), 20, cloud);

    // Small white cloud, lower right.
    final white = Paint()..color = Colors.white;
    final whiteEdge = Paint()
      ..color = const Color(0xFFD8C8AE)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5;
    final small = Path()
      ..addRRect(RRect.fromRectAndRadius(const Rect.fromLTWH(106, 76, 52, 14), const Radius.circular(7)))
      ..addOval(Rect.fromCircle(center: const Offset(124, 74), radius: 9))
      ..addOval(Rect.fromCircle(center: const Offset(142, 70), radius: 11));
    canvas.drawPath(small, white);
    canvas.drawPath(small, whiteEdge);

    // Soft wisps.
    final wisp = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3
      ..strokeCap = StrokeCap.round;
    canvas.drawLine(const Offset(12, 40), const Offset(34, 40), wisp);
    canvas.drawLine(const Offset(126, 30), const Offset(150, 30), wisp);
    canvas.drawLine(const Offset(20, 94), const Offset(46, 94), wisp);

    // Navy outlined open door + sign-out arrow.
    final navy = Paint()
      ..color = AppTheme.navy
      ..style = PaintingStyle.stroke
      ..strokeWidth = 4
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    final frame = Path()
      ..moveTo(62, 38)
      ..lineTo(50, 38)
      ..arcToPoint(const Offset(46, 42), radius: const Radius.circular(4), clockwise: false)
      ..lineTo(46, 86)
      ..arcToPoint(const Offset(50, 90), radius: const Radius.circular(4), clockwise: false)
      ..lineTo(62, 90);
    canvas.drawPath(frame, navy);

    final door = Path()
      ..moveTo(62, 38)
      ..lineTo(84, 30)
      ..lineTo(84, 90)
      ..lineTo(62, 82)
      ..close();
    canvas.drawPath(door, white);
    canvas.drawPath(door, navy);

    final arrow = Path()
      ..moveTo(78, 62)
      ..lineTo(108, 62)
      ..moveTo(100, 52)
      ..lineTo(110, 62)
      ..lineTo(100, 72);
    canvas.drawPath(arrow, navy);

    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class LogoutButton extends StatelessWidget {
  const LogoutButton({super.key, this.iconOnly = false});

  final bool iconOnly;

  @override
  Widget build(BuildContext context) {
    if (iconOnly) {
      return IconButton(
        tooltip: "Log out",
        onPressed: () => confirmAndLogout(context),
        icon: const Icon(Icons.logout),
      );
    }
    return TextButton.icon(
      onPressed: () => confirmAndLogout(context),
      icon: const Icon(Icons.logout),
      label: const Text("Log out"),
    );
  }
}
