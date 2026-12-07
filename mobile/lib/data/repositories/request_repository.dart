import '../../core/network/api_client.dart';
import '../../domain/models/pilot_constants.dart';
import '../../domain/models/service_request.dart';
import '../services/request_service.dart';

class RequestRepository {
  RequestRepository({required RequestService service}) : _service = service;

  final RequestService _service;

  Future<RequestAnalysisResult> analyzeRequest({
    required String description,
    PincodeCluster? pincodeCluster,
    ServiceCategory? categoryHint,
  }) async {
    final apiModel = await _service.analyzeRequest(
      description: description,
      pincodeCluster: pincodeCluster?.code,
      categoryHint: categoryHint?.apiValue,
    );
    return apiModel.toDomain();
  }

  Future<SubmittedServiceRequest> submitRequest({
    required ServiceCategory category,
    required PincodeCluster pincodeCluster,
    required String addressText,
    required String description,
    RequestAnalysisResult? analysis,
    List<MultipartUploadItem> images = const [],
  }) async {
    final uploadedUrls = images.isEmpty
        ? const <String>[]
        : await _service.uploadRequestImages(images);

    final apiModel = await _service.createRequest(
      category: category.apiValue,
      pincodeCluster: pincodeCluster.code,
      addressText: addressText,
      description: description,
      aiSummary: analysis?.summary,
      estimatedMinInr: analysis?.estimatedMinInr,
      estimatedMaxInr: analysis?.estimatedMaxInr,
      imageUrls: uploadedUrls,
    );
    return apiModel.toDomain();
  }

  Future<List<SubmittedServiceRequest>> getMyRequests() async {
    final models = await _service.fetchMyRequests();
    return models.map((m) => m.toDomain()).toList();
  }
}
