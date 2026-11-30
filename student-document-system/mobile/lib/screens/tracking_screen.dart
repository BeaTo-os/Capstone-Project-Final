import "package:material_ui/material_ui.dart";

import "../models/models.dart";
import "../widgets/status_chip.dart";

const workflowSteps = [
  "submitted",
  "under_verification",
  "for_processing",
  "ready_for_release",
  "released",
];

class TrackingScreen extends StatelessWidget {
  const TrackingScreen({super.key, required this.request});

  final DocumentRequest request;

  int get _currentIndex {
    if (request.status == "rejected") {
      return workflowSteps.indexOf("under_verification");
    }
    final index = workflowSteps.indexOf(request.status);
    return index < 0 ? 0 : index;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Status tracking")),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(request.requestNumber, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          StatusChip(status: request.status),
          if ((request.releaseInstructions ?? "").isNotEmpty) ...[
            const SizedBox(height: 16),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Text(request.releaseInstructions!),
              ),
            ),
          ],
          const SizedBox(height: 24),
          ...List.generate(workflowSteps.length, (index) {
            final status = workflowSteps[index];
            final reached = (index <= _currentIndex && request.status != "rejected") ||
                (request.status == "rejected" && index == 0);
            return ListTile(
              leading: Icon(
                reached ? Icons.check_circle : Icons.radio_button_unchecked,
                color: reached ? const Color(0xFF2F6B3F) : Colors.grey,
              ),
              title: Text(statusLabel(status)),
              subtitle: Text(index == _currentIndex ? "Current step" : (reached ? "Completed" : "Upcoming")),
            );
          }),
        ],
      ),
    );
  }
}
