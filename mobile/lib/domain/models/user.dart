import 'pilot_constants.dart';

class User {
  const User({
    required this.id,
    required this.phone,
    this.fullName,
    required this.roleMode,
    this.defaultPincode,
    required this.hasProfessionalProfile,
    required this.isActive,
  });

  final String id;
  final String phone;
  final String? fullName;
  final UserRoleMode roleMode;
  final PincodeCluster? defaultPincode;
  final bool hasProfessionalProfile;
  final bool isActive;
}
