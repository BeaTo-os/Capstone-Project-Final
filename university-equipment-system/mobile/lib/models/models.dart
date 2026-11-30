/// Typed models mapping JSON payloads from the Django REST Framework API.
library;

DateTime? _dt(dynamic v) => v == null ? null : DateTime.tryParse(v.toString())?.toLocal();
String _s(dynamic v, [String d = '']) => v == null ? d : v.toString();
int _i(dynamic v, [int d = 0]) => v is int ? v : int.tryParse(_s(v)) ?? d;
bool _b(dynamic v) => v == true;

String labelize(String raw) => raw
    .split('_')
    .where((p) => p.isNotEmpty)
    .map((p) => p[0].toUpperCase() + p.substring(1).toLowerCase())
    .join(' ');

class AppUser {
  final int id;
  final String username;
  final String fullName;
  final String email;
  final String role;
  final String roleDisplay;
  final String universityId;
  final String department;
  final String phone;
  final String firstName;
  final String lastName;

  AppUser({
    required this.id,
    required this.username,
    required this.fullName,
    required this.email,
    required this.role,
    required this.roleDisplay,
    required this.universityId,
    required this.department,
    required this.phone,
    required this.firstName,
    required this.lastName,
  });

  bool get isStaff => role == 'ADMINISTRATOR' || role == 'CUSTODIAN';
  bool get isBorrower => role == 'BORROWER';
  bool get isCustodian => role == 'CUSTODIAN';
  bool get isAdmin => role == 'ADMINISTRATOR';

  factory AppUser.fromJson(Map<String, dynamic> j) => AppUser(
        id: _i(j['id']),
        username: _s(j['username']),
        fullName: _s(j['full_name'], _s(j['username'])),
        email: _s(j['email']),
        role: _s(j['role']),
        roleDisplay: _s(j['role_display'], labelize(_s(j['role']))),
        universityId: _s(j['university_id']),
        department: _s(j['department']),
        phone: _s(j['phone_number']),
        firstName: _s(j['first_name']),
        lastName: _s(j['last_name']),
      );
}

class Equipment {
  final int id;
  final String name;
  final String assetCode;
  final String serialNumber;
  final String categoryName;
  final int categoryId;
  final String brand;
  final String model;
  final String description;
  final String locationName;
  final String locationLabel;
  final int locationId;
  final int totalQuantity;
  final int availableQuantity;
  final String condition;
  final String conditionDisplay;
  final String status;
  final String statusDisplay;
  final String? image;
  final String qrIdentifier;
  final bool isActive;
  final bool isReservable;
  final bool canManage;
  final List<Map<String, dynamic>> activeBorrowings;
  final List<Map<String, dynamic>> upcomingReservations;

  Equipment({
    required this.id,
    required this.name,
    required this.assetCode,
    required this.serialNumber,
    required this.categoryName,
    required this.categoryId,
    required this.brand,
    required this.model,
    required this.description,
    required this.locationName,
    required this.locationLabel,
    required this.locationId,
    required this.totalQuantity,
    required this.availableQuantity,
    required this.condition,
    required this.conditionDisplay,
    required this.status,
    required this.statusDisplay,
    required this.image,
    required this.qrIdentifier,
    required this.isActive,
    required this.isReservable,
    required this.canManage,
    this.activeBorrowings = const [],
    this.upcomingReservations = const [],
  });

  factory Equipment.fromJson(Map<String, dynamic> j) => Equipment(
        id: _i(j['id']),
        name: _s(j['name']),
        assetCode: _s(j['asset_code']),
        serialNumber: _s(j['serial_number']),
        categoryName: _s(j['category_name']),
        categoryId: _i(j['category']),
        brand: _s(j['brand']),
        model: _s(j['model']),
        description: _s(j['description']),
        locationName: _s(j['location_name']),
        locationLabel: _s(j['location_label']),
        locationId: _i(j['location']),
        totalQuantity: _i(j['total_quantity'], 1),
        availableQuantity: _i(j['available_quantity']),
        condition: _s(j['condition']),
        conditionDisplay: _s(j['condition_display']),
        status: _s(j['status']),
        statusDisplay: _s(j['status_display']),
        image: j['image'] == null ? null : _s(j['image']),
        qrIdentifier: _s(j['qr_identifier']),
        isActive: _b(j['is_active']),
        isReservable: _b(j['is_reservable']),
        canManage: _b(j['can_manage']),
        activeBorrowings: (j['active_borrowings'] as List? ?? const [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList(),
        upcomingReservations: (j['upcoming_reservations'] as List? ?? const [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList(),
      );
}

class Reservation {
  final int id;
  final String reference;
  final int equipmentId;
  final String equipmentName;
  final String assetCode;
  final String equipmentLocation;
  final String borrowerName;
  final String borrowerUniversityId;
  final int quantity;
  final DateTime? submittedAt;
  final DateTime? start;
  final DateTime? end;
  final String purpose;
  final String status;
  final String statusDisplay;
  final String reviewerName;
  final DateTime? reviewedAt;
  final String reviewRemarks;
  final String cancellationReason;
  final bool isCancellable;
  final bool isIssuable;
  final int? borrowingId;

  Reservation({
    required this.id,
    required this.reference,
    required this.equipmentId,
    required this.equipmentName,
    required this.assetCode,
    required this.equipmentLocation,
    required this.borrowerName,
    required this.borrowerUniversityId,
    required this.quantity,
    required this.submittedAt,
    required this.start,
    required this.end,
    required this.purpose,
    required this.status,
    required this.statusDisplay,
    required this.reviewerName,
    required this.reviewedAt,
    required this.reviewRemarks,
    required this.cancellationReason,
    required this.isCancellable,
    required this.isIssuable,
    required this.borrowingId,
  });

  factory Reservation.fromJson(Map<String, dynamic> j) => Reservation(
        id: _i(j['id']),
        reference: _s(j['reference_number']),
        equipmentId: _i(j['equipment']),
        equipmentName: _s(j['equipment_name']),
        assetCode: _s(j['equipment_asset_code']),
        equipmentLocation: _s(j['equipment_location']),
        borrowerName: _s(j['borrower_name']),
        borrowerUniversityId: _s(j['borrower_university_id']),
        quantity: _i(j['quantity'], 1),
        submittedAt: _dt(j['submitted_at']),
        start: _dt(j['requested_start']),
        end: _dt(j['requested_end']),
        purpose: _s(j['purpose']),
        status: _s(j['status']),
        statusDisplay: _s(j['status_display'], labelize(_s(j['status']))),
        reviewerName: _s(j['reviewer_name']),
        reviewedAt: _dt(j['reviewed_at']),
        reviewRemarks: _s(j['review_remarks']),
        cancellationReason: _s(j['cancellation_reason']),
        isCancellable: _b(j['is_cancellable']),
        isIssuable: _b(j['is_issuable']),
        borrowingId: j['borrowing_transaction_id'] == null ? null : _i(j['borrowing_transaction_id']),
      );
}

class Borrowing {
  final int id;
  final String reference;
  final String reservationReference;
  final String borrowerName;
  final String equipmentName;
  final String assetCode;
  final String equipmentLocation;
  final int quantity;
  final DateTime? issuedAt;
  final DateTime? expectedReturnAt;
  final DateTime? actualReturnAt;
  final String custodianName;
  final String conditionBefore;
  final String conditionBeforeDisplay;
  final String accessories;
  final String releaseRemarks;
  final String status;
  final String statusDisplay;
  final bool isOverdue;
  final int overdueDays;
  final String conditionOnReturn;
  final String conditionOnReturnDisplay;
  final String missingAccessories;
  final bool damageReported;
  final String damageNotes;
  final String returnRemarks;

  Borrowing({
    required this.id,
    required this.reference,
    required this.reservationReference,
    required this.borrowerName,
    required this.equipmentName,
    required this.assetCode,
    required this.equipmentLocation,
    required this.quantity,
    required this.issuedAt,
    required this.expectedReturnAt,
    required this.actualReturnAt,
    required this.custodianName,
    required this.conditionBefore,
    required this.conditionBeforeDisplay,
    required this.accessories,
    required this.releaseRemarks,
    required this.status,
    required this.statusDisplay,
    required this.isOverdue,
    required this.overdueDays,
    required this.conditionOnReturn,
    required this.conditionOnReturnDisplay,
    required this.missingAccessories,
    required this.damageReported,
    required this.damageNotes,
    required this.returnRemarks,
  });

  bool get isReturned => status == 'RETURNED';

  factory Borrowing.fromJson(Map<String, dynamic> j) => Borrowing(
        id: _i(j['id']),
        reference: _s(j['transaction_reference']),
        reservationReference: _s(j['reservation_reference']),
        borrowerName: _s(j['borrower_name']),
        equipmentName: _s(j['equipment_name']),
        assetCode: _s(j['equipment_asset_code']),
        equipmentLocation: _s(j['equipment_location']),
        quantity: _i(j['quantity'], 1),
        issuedAt: _dt(j['issued_at']),
        expectedReturnAt: _dt(j['expected_return_at']),
        actualReturnAt: _dt(j['actual_return_at']),
        custodianName: _s(j['issuing_custodian_name']),
        conditionBefore: _s(j['condition_before_release']),
        conditionBeforeDisplay: _s(j['condition_before_release_display']),
        accessories: _s(j['accessories_included']),
        releaseRemarks: _s(j['release_remarks']),
        status: _s(j['status']),
        statusDisplay: _s(j['status_display'], labelize(_s(j['status']))),
        isOverdue: _b(j['is_overdue']),
        overdueDays: _i(j['overdue_days']),
        conditionOnReturn: _s(j['condition_on_return']),
        conditionOnReturnDisplay: _s(j['condition_on_return_display']),
        missingAccessories: _s(j['missing_accessories']),
        damageReported: _b(j['damage_reported']),
        damageNotes: _s(j['damage_notes']),
        returnRemarks: _s(j['return_remarks']),
      );
}

class AppNotification {
  final int id;
  final String type;
  final String title;
  final String message;
  final bool isRead;
  final DateTime? createdAt;

  AppNotification({
    required this.id,
    required this.type,
    required this.title,
    required this.message,
    required this.isRead,
    required this.createdAt,
  });

  factory AppNotification.fromJson(Map<String, dynamic> j) => AppNotification(
        id: _i(j['id']),
        type: _s(j['notification_type']),
        title: _s(j['title']),
        message: _s(j['message']),
        isRead: _b(j['is_read']),
        createdAt: _dt(j['created_at']),
      );
}

class NamedOption {
  final int id;
  final String name;
  NamedOption(this.id, this.name);
  factory NamedOption.fromJson(Map<String, dynamic> j) => NamedOption(_i(j['id']), _s(j['name']));
}

class DashboardKpis {
  final Map<String, dynamic> raw;
  DashboardKpis(this.raw);
  int count(String key) => _i(raw[key]);
  double get utilization => (raw['utilization_rate'] as num?)?.toDouble() ?? 0;
}
