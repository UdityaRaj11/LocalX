import '../../core/network/api_client.dart';
import '../models/professional_models.dart';

class ProfessionalService {
  ProfessionalService({required ApiClient apiClient}) : _apiClient = apiClient;

  final ApiClient _apiClient;

  Future<ProfessionalApiModel> upsertProfile({
    required String category,
    required String pincodeCluster,
    String? localityName,
    required int experienceYears,
    String? bio,
  }) async {
    final payload = <String, dynamic>{
      'category': category,
      'pincode_cluster': pincodeCluster,
      'experience_years': experienceYears,
      if (localityName != null && localityName.trim().isNotEmpty)
        'locality_name': localityName.trim(),
      if (bio != null && bio.trim().isNotEmpty) 'bio': bio.trim(),
    };
    final json = await _apiClient.postJson('/professionals/profile', payload);
    return ProfessionalApiModel.fromJson(json);
  }

  Future<ProfessionalApiModel?> fetchMyProfile() async {
    try {
      final json = await _apiClient.getJson('/professionals/me');
      return ProfessionalApiModel.fromJson(json);
    } on ApiException catch (e) {
      if (e.statusCode == 404) {
        return null;
      }
      rethrow;
    }
  }

  Future<ProfessionalApiModel> setAvailability(bool isAvailable) async {
    final json = await _apiClient.patchJson(
      '/professionals/me/availability',
      {'is_available': isAvailable},
    );
    return ProfessionalApiModel.fromJson(json);
  }
}
