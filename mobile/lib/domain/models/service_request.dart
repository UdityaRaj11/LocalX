import 'pilot_constants.dart';

class RequestAnalysisResult {
  const RequestAnalysisResult({
    this.category,
    required this.isSupported,
    required this.summary,
    required this.estimatedMinInr,
    required this.estimatedMaxInr,
    required this.requiresInspection,
    required this.matchedTasks,
    required this.clarifyingNote,
    required this.provider,
  });

  final ServiceCategory? category;
  final bool isSupported;
  final String summary;
  final int estimatedMinInr;
  final int estimatedMaxInr;
  final bool requiresInspection;
  final List<String> matchedTasks;
  final String clarifyingNote;
  final String provider;
}

class SubmittedServiceRequest {
  const SubmittedServiceRequest({
    required this.requestId,
    required this.bookingId,
    required this.category,
    required this.pincodeCluster,
    required this.addressText,
    required this.description,
    this.aiSummary,
    this.estimatedMinInr,
    this.estimatedMaxInr,
    required this.imageUrls,
    required this.status,
    this.professionalId,
    this.professionalName,
    this.professionalPhone,
    this.finalAmountInr,
    this.paymentConfirmed = false,
    this.customerRating,
    this.customerFeedback,
    required this.createdAt,
  });

  final String requestId;
  final String bookingId;
  final ServiceCategory category;
  final PincodeCluster pincodeCluster;
  final String addressText;
  final String description;
  final String? aiSummary;
  final int? estimatedMinInr;
  final int? estimatedMaxInr;
  final List<String> imageUrls;
  final String status;
  final String? professionalId;
  final String? professionalName;
  final String? professionalPhone;
  final int? finalAmountInr;
  final bool paymentConfirmed;
  final int? customerRating;
  final String? customerFeedback;
  final DateTime createdAt;

  SubmittedServiceRequest copyWith({
    String? status,
    int? customerRating,
    String? customerFeedback,
  }) {
    return SubmittedServiceRequest(
      requestId: requestId,
      bookingId: bookingId,
      category: category,
      pincodeCluster: pincodeCluster,
      addressText: addressText,
      description: description,
      aiSummary: aiSummary,
      estimatedMinInr: estimatedMinInr,
      estimatedMaxInr: estimatedMaxInr,
      imageUrls: imageUrls,
      status: status ?? this.status,
      professionalId: professionalId,
      professionalName: professionalName,
      professionalPhone: professionalPhone,
      finalAmountInr: finalAmountInr,
      paymentConfirmed: paymentConfirmed,
      customerRating: customerRating ?? this.customerRating,
      customerFeedback: customerFeedback ?? this.customerFeedback,
      createdAt: createdAt,
    );
  }
}
