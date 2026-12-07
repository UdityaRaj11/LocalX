import '../../domain/models/job_booking.dart';
import '../services/booking_service.dart';

class BookingRepository {
  BookingRepository({required BookingService service}) : _service = service;

  final BookingService _service;

  Future<BroadcastFeedState> getJobFeed() => _service.fetchJobFeed();

  Future<List<AssignedJobBooking>> getMyJobs() => _service.fetchMyJobs();

  Future<AssignedJobBooking> acceptJob(String bookingId) =>
      _service.acceptJob(bookingId);

  Future<AssignedJobBooking> updateStatus(
    String bookingId, {
    required String status,
    String? note,
    int? finalAmountInr,
    bool? paymentConfirmed,
  }) =>
      _service.updateStatus(
        bookingId,
        status: status,
        note: note,
        finalAmountInr: finalAmountInr,
        paymentConfirmed: paymentConfirmed,
      );

  Future<AssignedJobBooking> confirmPayment(
    String bookingId, {
    int? finalAmountInr,
    String? note,
  }) =>
      _service.confirmPayment(
        bookingId,
        finalAmountInr: finalAmountInr,
        note: note,
      );

  Future<AssignedJobBooking> submitRating(
    String bookingId, {
    required int rating,
    String? feedback,
  }) =>
      _service.submitRating(bookingId, rating: rating, feedback: feedback);

  Future<NotificationFeedResult> getMyNotifications() =>
      _service.fetchMyNotifications();

  Future<void> markNotificationRead(String notificationId) =>
      _service.markNotificationRead(notificationId);
}
