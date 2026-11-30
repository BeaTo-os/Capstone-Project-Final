import "package:flutter_test/flutter_test.dart";
import "package:student_documents/models/models.dart";

void main() {
  test("parses a Django request list item", () {
    final request = DocumentRequest.fromJson({
      "id": 7,
      "request_number": "REQ-2026-00001",
      "document_type": 3,
      "document_type_name": "Certificate of Enrollment",
      "copies": 2,
      "purpose": "Scholarship",
      "status": "ready_for_release",
      "student_name": "Bea Student",
      "submitted_at": "2026-11-19T01:00:00Z",
      "release_instructions": "Bring a valid ID to the Records Office.",
    });
    expect(request.requestNumber, "REQ-2026-00001");
    expect(request.documentTypeName, "Certificate of Enrollment");
    expect(request.canUpload, isFalse);
    expect(statusLabel(request.status), "Ready for Release");
  });

  test("parses history and attachments on a detail payload", () {
    final request = DocumentRequest.fromJson({
      "id": 8,
      "request_number": "REQ-2026-00002",
      "document_type_name": "Transcript of Records",
      "copies": 1,
      "purpose": "Board exam",
      "status": "submitted",
      "attachments": [
        {"id": 1, "original_name": "id.pdf", "file_url": "http://example.com/id.pdf"},
      ],
      "history": [
        {
          "from_status": "",
          "to_status": "submitted",
          "notes": "Request submitted.",
          "created_at": "2026-11-19T01:00:00Z",
          "performed_by_name": "bea",
        },
      ],
    });
    expect(request.canUpload, isTrue);
    expect(request.attachments.single.originalName, "id.pdf");
    expect(request.history.single.toStatus, "submitted");
  });
}
