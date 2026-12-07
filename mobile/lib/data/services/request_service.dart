import '../../core/network/api_client.dart';
import '../models/request_models.dart';

class RequestService {
  RequestService({required ApiClient apiClient}) : _apiClient = apiClient;

  final ApiClient _apiClient;

  Future<RequestAnalysisApiModel> analyzeRequest({
    required String description,
    String? pincodeCluster,
    String? categoryHint,
  }) async {
    final payload = <String, dynamic>{
      'description': description,
      if (pincodeCluster != null) 'pincode_cluster': pincodeCluster,
      if (categoryHint != null) 'category_hint': categoryHint,
    };
    final json = await _apiClient.postJson('/requests/analyze', payload);
    return RequestAnalysisApiModel.fromJson(json);
  }

  Future<List<String>> uploadRequestImages(
    List<MultipartUploadItem> images,
  ) async {
    if (images.isEmpty) {
      return const [];
    }
    final json = await _apiClient.postMultipartFiles(
      '/uploads/request-images',
      'files',
      images,
    );
    final rawImages = json['images'] as List<dynamic>? ?? const [];
    return rawImages
        .cast<Map<String, dynamic>>()
        .map((item) => item['url'] as String)
        .toList();
  }

  Future<RequestBookingApiModel> createRequest({
    required String category,
    required String pincodeCluster,
    required String addressText,
    required String description,
    String? aiSummary,
    int? estimatedMinInr,
    int? estimatedMaxInr,
    required List<String> imageUrls,
  }) async {
    final payload = <String, dynamic>{
      'category': category,
      'pincode_cluster': pincodeCluster,
      'address_text': addressText,
      'description': description,
      if (aiSummary != null && aiSummary.isNotEmpty) 'ai_summary': aiSummary,
      if (estimatedMinInr != null) 'estimated_min_inr': estimatedMinInr,
      if (estimatedMaxInr != null) 'estimated_max_inr': estimatedMaxInr,
      'image_urls': imageUrls,
    };
    final json = await _apiClient.postJson('/requests', payload);
    return RequestBookingApiModel.fromJson(json);
  }

  Future<List<RequestBookingApiModel>> fetchMyRequests() async {
    final json = await _apiClient.getJson('/requests/my');
    final items = json['items'] as List<dynamic>? ?? const [];
    return items
        .cast<Map<String, dynamic>>()
        .map(RequestBookingApiModel.fromJson)
        .toList();
  }
}
