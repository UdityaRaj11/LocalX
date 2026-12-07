import '../../domain/models/pilot_constants.dart';
import '../../domain/models/professional_profile.dart';
import '../services/professional_service.dart';

class ProfessionalRepository {
  ProfessionalRepository({required ProfessionalService service})
      : _service = service;

  final ProfessionalService _service;

  Future<ProfessionalProfile?> getMyProfile() async {
    final model = await _service.fetchMyProfile();
    return model?.toDomain();
  }

  Future<ProfessionalProfile> saveProfile({
    required ServiceCategory category,
    required PincodeCluster pincodeCluster,
    String? localityName,
    required int experienceYears,
    String? bio,
  }) async {
    final model = await _service.upsertProfile(
      category: category.apiValue,
      pincodeCluster: pincodeCluster.code,
      localityName: localityName,
      experienceYears: experienceYears,
      bio: bio,
    );
    return model.toDomain();
  }

  Future<ProfessionalProfile> setAvailability(bool isAvailable) async {
    final model = await _service.setAvailability(isAvailable);
    return model.toDomain();
  }
}
