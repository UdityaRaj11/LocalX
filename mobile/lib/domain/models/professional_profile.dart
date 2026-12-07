import 'pilot_constants.dart';

class ProfessionalProfile {
  const ProfessionalProfile({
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
  final ServiceCategory category;
  final PincodeCluster pincodeCluster;
  final String? localityName;
  final int experienceYears;
  final String? bio;
  final bool isVerified;
  final bool isAvailable;
  final double ratingAvg;
  final int completedJobsCount;
}
