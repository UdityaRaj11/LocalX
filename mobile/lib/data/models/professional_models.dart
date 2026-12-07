import '../../domain/models/pilot_constants.dart';
import '../../domain/models/professional_profile.dart';

class ProfessionalApiModel {
  const ProfessionalApiModel({
    required this.id,
    required this.userId,
    required this.phone,
    this.fullName,
    required this.category,
    required this.pincodeCluster,
    this.localityName,
    required this.experienceYears,
    this.bio,
    required this.isVerified,
    required this.isAvailable,
    required this.ratingAvg,
    required this.completedJobsCount,
  });

  final String id;
  final String userId;
  final String phone;
  final String? fullName;
  final String category;
  final String pincodeCluster;
  final String? localityName;
  final int experienceYears;
  final String? bio;
  final bool isVerified;
  final bool isAvailable;
  final double ratingAvg;
  final int completedJobsCount;

  factory ProfessionalApiModel.fromJson(Map<String, dynamic> json) {
    final rawRating = json['rating_avg'];
    final parsedRating = rawRating is num
        ? rawRating.toDouble()
        : double.tryParse(rawRating?.toString() ?? '0') ?? 0.0;

    return ProfessionalApiModel(
      id: json['id'].toString(),
      userId: json['user_id'].toString(),
      phone: json['phone'] as String,
      fullName: json['full_name'] as String?,
      category: json['category'] as String,
      pincodeCluster: json['pincode_cluster'] as String,
      localityName: json['locality_name'] as String?,
      experienceYears: (json['experience_years'] as int?) ?? 0,
      bio: json['bio'] as String?,
      isVerified: (json['is_verified'] as bool?) ?? false,
      isAvailable: (json['is_available'] as bool?) ?? false,
      ratingAvg: parsedRating,
      completedJobsCount: (json['completed_jobs_count'] as int?) ?? 0,
    );
  }

  ProfessionalProfile toDomain() {
    return ProfessionalProfile(
      id: id,
      userId: userId,
      phone: phone,
      fullName: fullName,
      category: ServiceCategory.fromApi(category),
      pincodeCluster: PincodeCluster.fromCode(pincodeCluster),
      localityName: localityName,
      experienceYears: experienceYears,
      bio: bio,
      isVerified: isVerified,
      isAvailable: isAvailable,
      ratingAvg: ratingAvg,
      completedJobsCount: completedJobsCount,
    );
  }
}
