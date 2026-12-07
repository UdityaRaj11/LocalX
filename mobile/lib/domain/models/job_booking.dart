import 'pilot_constants.dart';

class BookingEventItem {
  const BookingEventItem({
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
}

class BroadcastJobItem {
  const BroadcastJobItem({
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
  final ServiceCategory category;
  final PincodeCluster pincodeCluster;
  final String localityLabel;
  final String summary;
  final int? estimatedMinInr;
  final int? estimatedMaxInr;
  final List<String> imageUrls;
  final String status;
  final DateTime createdAt;
}

class BroadcastFeedState {
  const BroadcastFeedState({
    required this.eligible,
    this.eligibilityReason,
    required this.items,
  });

  final bool eligible;
  final String? eligibilityReason;
  final List<BroadcastJobItem> items;
}

class AssignedJobBooking {
  const AssignedJobBooking({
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
  final ServiceCategory category;
  final PincodeCluster pincodeCluster;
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
  final List<BookingEventItem> events;
}

class AppNotificationItem {
  const AppNotificationItem({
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
}

class NotificationFeedResult {
  const NotificationFeedResult({
    required this.items,
    required this.unreadCount,
    this.ntfyTopic,
  });

  final List<AppNotificationItem> items;
  final int unreadCount;
  final String? ntfyTopic;
}
