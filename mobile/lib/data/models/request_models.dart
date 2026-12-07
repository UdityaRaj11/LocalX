import '../../domain/models/pilot_constants.dart';
import '../../domain/models/service_request.dart';

class RequestAnalysisApiModel {
  const RequestAnalysisApiModel({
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

  final String? category;
  final bool isSupported;
  final String summary;
  final int estimatedMinInr;
  final int estimatedMaxInr;
  final bool requiresInspection;
  final List<String> matchedTasks;
  final String clarifyingNote;
  final String provider;

  factory RequestAnalysisApiModel.fromJson(Map<String, dynamic> json) {
    final tasks = (json['matched_tasks'] as List<dynamic>? ?? const [])
        .map((e) => e.toString())
        .toList();
    return RequestAnalysisApiModel(
      category: json['category'] as String?,
      isSupported: (json['is_supported'] as bool?) ?? true,
      summary: json['summary'] as String,
      estimatedMinInr: json['estimated_min_inr'] as int,
      estimatedMaxInr: json['estimated_max_inr'] as int,
      requiresInspection: (json['requires_inspection'] as bool?) ?? true,
      matchedTasks: tasks,
      clarifyingNote: (json['clarifying_note'] as String?) ?? '',
      provider: (json['provider'] as String?) ?? 'groq',
    );
  }

  RequestAnalysisResult toDomain() {
    return RequestAnalysisResult(
      category: category == null ? null : ServiceCategory.fromApi(category!),
      isSupported: isSupported,
      summary: summary,
      estimatedMinInr: estimatedMinInr,
      estimatedMaxInr: estimatedMaxInr,
      requiresInspection: requiresInspection,
      matchedTasks: matchedTasks,
      clarifyingNote: clarifyingNote,
      provider: provider,
    );
  }
}

class RequestBookingApiModel {
  const RequestBookingApiModel({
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
  final String category;
  final String pincodeCluster;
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

  factory RequestBookingApiModel.fromJson(Map<String, dynamic> json) {
    final urls = (json['image_urls'] as List<dynamic>? ?? const [])
        .map((e) => e.toString())
        .toList();
    return RequestBookingApiModel(
      requestId: json['request_id'].toString(),
      bookingId: json['booking_id'].toString(),
      category: json['category'] as String,
      pincodeCluster: json['pincode_cluster'] as String,
      addressText: json['address_text'] as String,
      description: json['description'] as String,
      aiSummary: json['ai_summary'] as String?,
      estimatedMinInr: json['estimated_min_inr'] as int?,
      estimatedMaxInr: json['estimated_max_inr'] as int?,
      imageUrls: urls,
      status: json['status'] as String,
      professionalId: json['professional_id']?.toString(),
      professionalName: json['professional_name'] as String?,
      professionalPhone: json['professional_phone'] as String?,
      finalAmountInr: json['final_amount_inr'] as int?,
      paymentConfirmed: (json['payment_confirmed'] as bool?) ?? false,
      customerRating: json['customer_rating'] as int?,
      customerFeedback: json['customer_feedback'] as String?,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  SubmittedServiceRequest toDomain() {
    return SubmittedServiceRequest(
      requestId: requestId,
      bookingId: bookingId,
      category: ServiceCategory.fromApi(category),
      pincodeCluster: PincodeCluster.fromCode(pincodeCluster),
      addressText: addressText,
      description: description,
      aiSummary: aiSummary,
      estimatedMinInr: estimatedMinInr,
      estimatedMaxInr: estimatedMaxInr,
      imageUrls: imageUrls,
      status: status,
      professionalId: professionalId,
      professionalName: professionalName,
      professionalPhone: professionalPhone,
      finalAmountInr: finalAmountInr,
      paymentConfirmed: paymentConfirmed,
      customerRating: customerRating,
      customerFeedback: customerFeedback,
      createdAt: createdAt,
    );
  }
}
