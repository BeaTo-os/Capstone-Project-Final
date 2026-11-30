class UserAccount {
  UserAccount({
    required this.id,
    required this.username,
    required this.email,
    required this.firstName,
    required this.lastName,
    required this.role,
    this.profile,
  });

  final int id;
  final String username;
  final String email;
  final String firstName;
  final String lastName;
  final String role;
  final Profile? profile;

  bool get isStudent => role == "student";
  bool get isStaff => role == "staff" || role == "admin";
  String get displayName {
    final name = "$firstName $lastName".trim();
    return name.isEmpty ? username : name;
  }

  factory UserAccount.fromJson(Map<String, dynamic> json) {
    return UserAccount(
      id: json["id"] as int,
      username: json["username"] as String? ?? "",
      email: json["email"] as String? ?? "",
      firstName: json["first_name"] as String? ?? "",
      lastName: json["last_name"] as String? ?? "",
      role: json["role"] as String? ?? "student",
      profile: json["profile"] is Map<String, dynamic>
          ? Profile.fromJson(json["profile"] as Map<String, dynamic>)
          : null,
    );
  }
}

class Profile {
  Profile({
    this.studentNumber,
    this.employeeId,
    this.course,
    this.yearLevel,
    this.contactNumber,
    this.address,
  });

  final String? studentNumber;
  final String? employeeId;
  final String? course;
  final String? yearLevel;
  final String? contactNumber;
  final String? address;

  factory Profile.fromJson(Map<String, dynamic> json) {
    return Profile(
      studentNumber: json["student_number"] as String?,
      employeeId: json["employee_id"] as String?,
      course: json["course"] as String?,
      yearLevel: json["year_level"] as String?,
      contactNumber: json["contact_number"] as String?,
      address: json["address"] as String?,
    );
  }
}

class DocumentRequirement {
  DocumentRequirement({
    required this.id,
    required this.name,
    required this.description,
    required this.isMandatory,
    required this.allowedExtensions,
    required this.maxFileSizeMb,
  });

  final int id;
  final String name;
  final String description;
  final bool isMandatory;
  final String allowedExtensions;
  final int maxFileSizeMb;

  factory DocumentRequirement.fromJson(Map<String, dynamic> json) {
    return DocumentRequirement(
      id: json["id"] as int,
      name: json["name"] as String? ?? "",
      description: json["description"] as String? ?? "",
      isMandatory: json["is_mandatory"] as bool? ?? true,
      allowedExtensions: json["allowed_extensions"] as String? ?? "pdf,jpg,png",
      maxFileSizeMb: json["max_file_size_mb"] as int? ?? 5,
    );
  }
}

class DocumentType {
  DocumentType({
    required this.id,
    required this.code,
    required this.name,
    required this.description,
    required this.guidelines,
    required this.processingDays,
    this.requirements = const [],
  });

  final int id;
  final String code;
  final String name;
  final String description;
  final String guidelines;
  final int processingDays;
  final List<DocumentRequirement> requirements;

  factory DocumentType.fromJson(Map<String, dynamic> json) {
    return DocumentType(
      id: json["id"] as int,
      code: json["code"] as String? ?? "",
      name: json["name"] as String? ?? "",
      description: json["description"] as String? ?? "",
      guidelines: json["guidelines"] as String? ?? "",
      processingDays: json["processing_days"] as int? ?? 0,
      requirements: [
        for (final item in json["requirements"] as List? ?? [])
          DocumentRequirement.fromJson(item as Map<String, dynamic>),
      ],
    );
  }
}

class RequestAttachment {
  RequestAttachment({
    required this.id,
    required this.originalName,
    this.fileUrl,
  });

  final int id;
  final String originalName;
  final String? fileUrl;

  factory RequestAttachment.fromJson(Map<String, dynamic> json) {
    return RequestAttachment(
      id: json["id"] as int,
      originalName: json["original_name"] as String? ?? "file",
      fileUrl: json["file_url"] as String? ?? json["file"] as String?,
    );
  }
}

class RequestHistory {
  RequestHistory({
    required this.fromStatus,
    required this.toStatus,
    required this.notes,
    required this.createdAt,
    this.performedByName,
  });

  final String fromStatus;
  final String toStatus;
  final String notes;
  final DateTime? createdAt;
  final String? performedByName;

  factory RequestHistory.fromJson(Map<String, dynamic> json) {
    return RequestHistory(
      fromStatus: json["from_status"] as String? ?? "",
      toStatus: json["to_status"] as String? ?? "",
      notes: json["notes"] as String? ?? "",
      createdAt: json["created_at"] == null ? null : DateTime.tryParse(json["created_at"] as String),
      performedByName: json["performed_by_name"] as String?,
    );
  }
}

class DocumentRequest {
  DocumentRequest({
    required this.id,
    required this.requestNumber,
    required this.documentTypeName,
    required this.copies,
    required this.purpose,
    required this.status,
    this.documentTypeId,
    this.studentName,
    this.studentUsername,
    this.studentNumber,
    this.assignedToName,
    this.reviewNotes,
    this.submittedAt,
    this.rejectionReason,
    this.releaseInstructions,
    this.history = const [],
    this.attachments = const [],
    this.documentType,
  });

  final int id;
  final String requestNumber;
  final String documentTypeName;
  final int copies;
  final String purpose;
  final String status;
  final int? documentTypeId;
  final String? studentName;
  final String? studentUsername;
  final String? studentNumber;
  final String? assignedToName;
  final String? reviewNotes;
  final DateTime? submittedAt;
  final String? rejectionReason;
  final String? releaseInstructions;
  final List<RequestHistory> history;
  final List<RequestAttachment> attachments;
  final DocumentType? documentType;

  bool get canUpload => status == "submitted" || status == "under_verification";

  factory DocumentRequest.fromJson(Map<String, dynamic> json) {
    return DocumentRequest(
      id: json["id"] as int,
      requestNumber: json["request_number"] as String? ?? "",
      documentTypeId: json["document_type"] as int?,
      documentTypeName: json["document_type_name"] as String? ??
          (json["document_type_detail"] is Map ? json["document_type_detail"]["name"] as String? : null) ??
          "Document",
      copies: json["copies"] as int? ?? 1,
      purpose: json["purpose"] as String? ?? "",
      status: json["status"] as String? ?? "submitted",
      studentName: json["student_name"] as String?,
      studentUsername: json["student_username"] as String?,
      studentNumber: json["student_number"] as String?,
      assignedToName: json["assigned_to_name"] as String?,
      reviewNotes: json["review_notes"] as String?,
      submittedAt: json["submitted_at"] == null ? null : DateTime.tryParse(json["submitted_at"] as String),
      rejectionReason: json["rejection_reason"] as String?,
      releaseInstructions: json["release_instructions"] as String?,
      documentType: json["document_type_detail"] is Map<String, dynamic>
          ? DocumentType.fromJson(json["document_type_detail"] as Map<String, dynamic>)
          : null,
      history: [
        for (final item in json["history"] as List? ?? [])
          RequestHistory.fromJson(item as Map<String, dynamic>),
      ],
      attachments: [
        for (final item in json["attachments"] as List? ?? [])
          RequestAttachment.fromJson(item as Map<String, dynamic>),
      ],
    );
  }
}

class AppNotification {
  AppNotification({
    required this.id,
    required this.title,
    required this.message,
    required this.isRead,
    this.createdAt,
  });

  final int id;
  final String title;
  final String message;
  final bool isRead;
  final DateTime? createdAt;

  factory AppNotification.fromJson(Map<String, dynamic> json) {
    return AppNotification(
      id: json["id"] as int,
      title: json["title"] as String? ?? "",
      message: json["message"] as String? ?? "",
      isRead: json["is_read"] as bool? ?? false,
      createdAt: json["created_at"] == null ? null : DateTime.tryParse(json["created_at"] as String),
    );
  }
}

String statusLabel(String status) {
  switch (status) {
    case "submitted":
      return "Submitted";
    case "under_verification":
      return "Under Verification";
    case "for_processing":
      return "For Processing";
    case "ready_for_release":
      return "Ready for Release";
    case "released":
      return "Released";
    case "rejected":
      return "Rejected";
    default:
      return status;
  }
}
