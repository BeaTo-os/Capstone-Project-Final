import "package:flutter_test/flutter_test.dart";

import "package:student_documents/models/models.dart";

void main() {
  test("status labels match the required workflow", () {
    expect(statusLabel("submitted"), "Submitted");
    expect(statusLabel("under_verification"), "Under Verification");
    expect(statusLabel("for_processing"), "For Processing");
    expect(statusLabel("ready_for_release"), "Ready for Release");
    expect(statusLabel("released"), "Released");
    expect(statusLabel("rejected"), "Rejected");
    expect(statusLabel("returned"), "Returned for Corrections");
  });
}
