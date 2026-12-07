import '../../domain/models/job_booking.dart';
import '../../domain/models/pilot_constants.dart';

class BookingEventApiModel {
  const BookingEventApiModel({
    required this.id,
    this.fromStatus,
    required this.toStatus,
    this.note,
    required this.createdAt,
  });

  final String id;
  final String? fromStatus;
  final String toStatus;
  final String? note;
  final DateTime createdAt;

  factory BookingEventApiModel.fromJson(Map<String, dynamic> json) {
    return BookingEventApiModel(
      id: json['id'].toString(),
      fromStatus: json['from_status'] as String?,
      toStatus: json['to_status'] as String,
      note: json['note'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  BookingEventItem toDomain() {
    return BookingEventItem(
      id: id,
      fromStatus: fromStatus,
      toStatus: toStatus,
      note: note,
      createdAt: createdAt,
    );
  }
}

class BroadcastJobApiModel {
  const BroadcastJobApiModel({
    required this.bookingId,
    required this.requestId,
    required this.category,
    required this.pincodeCluster,
    required this.localityLabel,
    required this.summary,
    this.estimatedMinInr,
    this.estimatedMaxInr,
    required this.imageUrls,
    required this.status,
    required this.createdAt,
  });

  final String bookingId;
  final String requestId;
  final String category;
  final String pincodeCluster;
  final String localityLabel;
  final String summary;
  final int? estimatedMinInr;
  final int? estimatedMaxInr;
  final List<String> imageUrls;
  final String status;
  final DateTime createdAt;

  factory BroadcastJobApiModel.fromJson(Map<String, dynamic> json) {
    final urls = (json['image_urls'] as List<dynamic>? ?? const [])
        .map((e) => e.toString())
        .toList();
    return BroadcastJobApiModel(
      bookingId: json['booking_id'].toString(),
      requestId: json['request_id'].toString(),
      category: json['category'] as String,
      pincodeCluster: json['pincode_cluster'] as String,
      localityLabel: json['locality_label'] as String,
      summary: json['summary'] as String,
      estimatedMinInr: json['estimated_min_inr'] as int?,
      estimatedMaxInr: json['estimated_max_inr'] as int?,
      imageUrls: urls,
      status: json['status'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  BroadcastJobItem toDomain() {
    return BroadcastJobItem(
      bookingId: bookingId,
      requestId: requestId,
      category: ServiceCategory.fromApi(category),
      pincodeCluster: PincodeCluster.fromCode(pincodeCluster),
      localityLabel: localityLabel,
      summary: summary,
      estimatedMinInr: estimatedMinInr,
      estimatedMaxInr: estimatedMaxInr,
      imageUrls: imageUrls,
      status: status,
      createdAt: createdAt,
    );
  }
}

class AssignedBookingApiModel {
  const AssignedBookingApiModel({
    required this.bookingId,
    required this.requestId,
    required this.category,
    required this.pincodeCluster,
    required this.localityLabel,
    required this.summary,
    required this.description,
    required this.addressText,
    this.customerName,
    required this.customerPhone,
    this.professionalId,
    this.professionalName,
    this.professionalPhone,
    this.estimatedMinInr,
    this.estimatedMaxInr,
    this.finalAmountInr,
    this.paymentConfirmed = false,
    this.customerRating,
    this.customerFeedback,
    required this.imageUrls,
    required this.status,
    this.acceptedAt,
    this.completedAt,
    required this.createdAt,
    this.events = const [],
  });

  final String bookingId;
  final String requestId;
  final String category;
  final String pincodeCluster;
  final String localityLabel;
  final String summary;
  final String description;
  final String addressText;
  final String? customerName;
  final String customerPhone;
  final String? professionalId;
  final String? professionalName;
  final String? professionalPhone;
  final int? estimatedMinInr;
  final int? estimatedMaxInr;
  final int? finalAmountInr;
  final bool paymentConfirmed;
  final int? customerRating;
  final String? customerFeedback;
  final List<String> imageUrls;
  final String status;
  final DateTime? acceptedAt;
  final DateTime? completedAt;
  final DateTime createdAt;
  final List<BookingEventApiModel> events;

  factory AssignedBookingApiModel.fromJson(Map<String, dynamic> json) {
    final urls = (json['image_urls'] as List<dynamic>? ?? const [])
        .map((e) => e.toString())
        .toList();
    final rawEvents = json['events'] as List<dynamic>? ?? const [];
    return AssignedBookingApiModel(
      bookingId: json['booking_id'].toString(),
      requestId: json['request_id'].toString(),
      category: json['category'] as String,
      pincodeCluster: json['pincode_cluster'] as String,
      localityLabel: json['locality_label'] as String,
      summary: json['summary'] as String,
      description: json['description'] as String,
      addressText: json['address_text'] as String,
      customerName: json['customer_name'] as String?,
      customerPhone: json['customer_phone'] as String,
      professionalId: json['professional_id']?.toString(),
      professionalName: json['professional_name'] as String?,
      professionalPhone: json['professional_phone'] as String?,
      estimatedMinInr: json['estimated_min_inr'] as int?,
      estimatedMaxInr: json['estimated_max_inr'] as int?,
      finalAmountInr: json['final_amount_inr'] as int?,
      paymentConfirmed: (json['payment_confirmed'] as bool?) ?? false,
      customerRating: json['customer_rating'] as int?,
      customerFeedback: json['customer_feedback'] as String?,
      imageUrls: urls,
      status: json['status'] as String,
      acceptedAt: json['accepted_at'] == null
          ? null
          : DateTime.parse(json['accepted_at'] as String),
      completedAt: json['completed_at'] == null
          ? null
          : DateTime.parse(json['completed_at'] as String),
      createdAt: DateTime.parse(json['created_at'] as String),
      events: rawEvents
          .cast<Map<String, dynamic>>()
          .map(BookingEventApiModel.fromJson)
          .toList(),
    );
  }

  AssignedJobBooking toDomain() {
    return AssignedJobBooking(
      bookingId: bookingId,
      requestId: requestId,
      category: ServiceCategory.fromApi(category),
      pincodeCluster: PincodeCluster.fromCode(pincodeCluster),
      localityLabel: localityLabel,
      summary: summary,
      description: description,
      addressText: addressText,
      customerName: customerName,
      customerPhone: customerPhone,
      professionalId: professionalId,
      professionalName: professionalName,
      professionalPhone: professionalPhone,
      estimatedMinInr: estimatedMinInr,
      estimatedMaxInr: estimatedMaxInr,
      finalAmountInr: finalAmountInr,
      paymentConfirmed: paymentConfirmed,
      customerRating: customerRating,
      customerFeedback: customerFeedback,
      imageUrls: imageUrls,
      status: status,
      acceptedAt: acceptedAt,
      completedAt: completedAt,
      createdAt: createdAt,
      events: events.map((e) => e.toDomain()).toList(),
    );
  }
}

class NotificationApiModel {
  const NotificationApiModel({
    required this.id,
    this.bookingId,
    required this.eventType,
    required this.title,
    required this.body,
    required this.isRead,
    required this.createdAt,
  });

  final String id;
  final String? bookingId;
  final String eventType;
  final String title;
  final String body;
  final bool isRead;
  final DateTime createdAt;

  factory NotificationApiModel.fromJson(Map<String, dynamic> json) {
    return NotificationApiModel(
      id: json['id'].toString(),
      bookingId: json['booking_id']?.toString(),
      eventType: json['event_type'] as String,
      title: json['title'] as String,
      body: json['body'] as String,
      isRead: (json['is_read'] as bool?) ?? false,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  AppNotificationItem toDomain() {
    return AppNotificationItem(
      id: id,
      bookingId: bookingId,
      eventType: eventType,
      title: title,
      body: body,
      isRead: isRead,
      createdAt: createdAt,
    );
  }
}
