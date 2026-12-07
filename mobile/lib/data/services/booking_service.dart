import '../../core/network/api_client.dart';
import '../../domain/models/job_booking.dart';
import '../models/booking_models.dart';

class BookingService {
  BookingService({required ApiClient apiClient}) : _apiClient = apiClient;

  final ApiClient _apiClient;

  Future<BroadcastFeedState> fetchJobFeed() async {
    final json = await _apiClient.getJson('/bookings/feed');
    final eligible = (json['eligible'] as bool?) ?? false;
    final reason = json['eligibility_reason'] as String?;
    final rawItems = json['items'] as List<dynamic>? ?? const [];
    final items = rawItems
        .cast<Map<String, dynamic>>()
        .map((m) => BroadcastJobApiModel.fromJson(m).toDomain())
        .toList();
    return BroadcastFeedState(
      eligible: eligible,
      eligibilityReason: reason,
      items: items,
    );
  }

  Future<List<AssignedJobBooking>> fetchMyJobs() async {
    final json = await _apiClient.getJson('/bookings/my-jobs');
    final rawItems = json['items'] as List<dynamic>? ?? const [];
    return rawItems
        .cast<Map<String, dynamic>>()
        .map((m) => AssignedBookingApiModel.fromJson(m).toDomain())
        .toList();
  }

  Future<AssignedJobBooking> acceptJob(String bookingId) async {
    final json = await _apiClient.postJson('/bookings/$bookingId/accept', {});
    final bookingJson = json['booking'] as Map<String, dynamic>;
    return AssignedBookingApiModel.fromJson(bookingJson).toDomain();
  }

  Future<AssignedJobBooking> updateStatus(
    String bookingId, {
    required String status,
    String? note,
    int? finalAmountInr,
    bool? paymentConfirmed,
  }) async {
    final payload = <String, dynamic>{
      'status': status,
      if (note != null && note.trim().isNotEmpty) 'note': note.trim(),
      if (finalAmountInr != null) 'final_amount_inr': finalAmountInr,
      if (paymentConfirmed != null) 'payment_confirmed': paymentConfirmed,
    };
    final json = await _apiClient.postJson('/bookings/$bookingId/status', payload);
    return AssignedBookingApiModel.fromJson(json).toDomain();
  }

  Future<AssignedJobBooking> confirmPayment(
    String bookingId, {
    int? finalAmountInr,
    String? note,
  }) async {
    final payload = <String, dynamic>{
      if (finalAmountInr != null) 'final_amount_inr': finalAmountInr,
      if (note != null && note.trim().isNotEmpty) 'note': note.trim(),
    };
    final json =
        await _apiClient.postJson('/bookings/$bookingId/confirm-payment', payload);
    return AssignedBookingApiModel.fromJson(json).toDomain();
  }

  Future<AssignedJobBooking> submitRating(
    String bookingId, {
    required int rating,
    String? feedback,
  }) async {
    final payload = <String, dynamic>{
      'rating': rating,
      if (feedback != null && feedback.trim().isNotEmpty)
        'feedback': feedback.trim(),
    };
    final json = await _apiClient.postJson('/bookings/$bookingId/rating', payload);
    return AssignedBookingApiModel.fromJson(json).toDomain();
  }

  Future<NotificationFeedResult> fetchMyNotifications() async {
    final json = await _apiClient.getJson('/notifications/my');
    final rawItems = json['items'] as List<dynamic>? ?? const [];
    final items = rawItems
        .cast<Map<String, dynamic>>()
        .map((m) => NotificationApiModel.fromJson(m).toDomain())
        .toList();
    return NotificationFeedResult(
      items: items,
      unreadCount: (json['unread_count'] as int?) ?? 0,
      ntfyTopic: json['ntfy_topic'] as String?,
    );
  }

  Future<void> markNotificationRead(String notificationId) async {
    await _apiClient.postJson('/notifications/$notificationId/read', {});
  }
}
