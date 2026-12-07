import '../../domain/models/pilot_constants.dart';
import '../../domain/models/user.dart';

class OtpRequestResponse {
  const OtpRequestResponse({
    required this.phone,
    required this.expiresInSeconds,
    required this.message,
    this.devOtp,
  });

  final String phone;
  final int expiresInSeconds;
  final String message;
  final String? devOtp;

  factory OtpRequestResponse.fromJson(Map<String, dynamic> json) {
    return OtpRequestResponse(
      phone: json['phone'] as String,
      expiresInSeconds: json['expires_in_seconds'] as int,
      message: json['message'] as String,
      devOtp: json['dev_otp'] as String?,
    );
  }
}

class UserApiModel {
  const UserApiModel({
    required this.id,
    required this.phone,
    this.fullName,
    required this.role,
    this.defaultPincode,
    required this.hasProfessionalProfile,
    required this.isActive,
  });

  final String id;
  final String phone;
  final String? fullName;
  final String role;
  final String? defaultPincode;
  final bool hasProfessionalProfile;
  final bool isActive;

  factory UserApiModel.fromJson(Map<String, dynamic> json) {
    return UserApiModel(
      id: json['id'].toString(),
      phone: json['phone'] as String,
      fullName: json['full_name'] as String?,
      role: json['role'] as String,
      defaultPincode: json['default_pincode'] as String?,
      hasProfessionalProfile: (json['has_professional_profile'] as bool?) ?? false,
      isActive: (json['is_active'] as bool?) ?? true,
    );
  }

  User toDomain() {
    return User(
      id: id,
      phone: phone,
      fullName: fullName,
      roleMode: UserRoleMode.fromApi(role),
      defaultPincode: defaultPincode == null ? null : PincodeCluster.fromCode(defaultPincode),
      hasProfessionalProfile: hasProfessionalProfile,
      isActive: isActive,
    );
  }
}

class AuthTokenResponse {
  const AuthTokenResponse({
    required this.accessToken,
    required this.tokenType,
    required this.expiresInSeconds,
    required this.user,
  });

  final String accessToken;
  final String tokenType;
  final int expiresInSeconds;
  final UserApiModel user;

  factory AuthTokenResponse.fromJson(Map<String, dynamic> json) {
    return AuthTokenResponse(
      accessToken: json['access_token'] as String,
      tokenType: (json['token_type'] as String?) ?? 'bearer',
      expiresInSeconds: json['expires_in_seconds'] as int,
      user: UserApiModel.fromJson(json['user'] as Map<String, dynamic>),
    );
  }
}
