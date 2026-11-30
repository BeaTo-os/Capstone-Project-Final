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
    expect(request.isReadyForRelease, isTrue);
    expect(statusLabel(request.status), "Ready for Release");
    expect(
      request.releaseInstructionsBanner,
      "Release Instructions: Bring a valid ID to the Records Office.",
    );
  });

  test("ready request falls back when API returns generic tracking text", () {
    final request = DocumentRequest.fromJson({
      "id": 9,
      "request_number": "REQ-2026-00003",
      "document_type_name": "Certificate of Enrollment",
      "copies": 1,
      "purpose": "Enrollment",
      "status": "ready_for_release",
      "release_instructions": "Track this request for updates from the Records Office.",
    });
    expect(request.releaseInstructionsBanner!.startsWith("Release Instructions:"), isTrue);
    expect(request.releaseInstructionsBanner!.contains("Track this request"), isFalse);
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

  test("UserAccount role helpers separate student, staff, and admin", () {
    final student = UserAccount.fromJson({"id": 1, "username": "stu", "role": "student"});
    final staff = UserAccount.fromJson({"id": 2, "username": "stf", "role": "staff"});
    final admin = UserAccount.fromJson({"id": 3, "username": "adm", "role": "admin"});

    expect(student.isStudent, isTrue);
    expect(student.isStaff, isFalse);

    expect(staff.isRecordsStaff, isTrue);
    expect(staff.isAdmin, isFalse);
    expect(staff.isStaff, isTrue);

    expect(admin.isAdmin, isTrue);
    expect(admin.isRecordsStaff, isFalse);
    expect(admin.isStaff, isTrue);
  });
}
