import '../../core/network/api_client.dart';
import '../models/auth_models.dart';

class AuthService {
  AuthService({required ApiClient apiClient}) : _apiClient = apiClient;

  final ApiClient _apiClient;

  Future<OtpRequestResponse> requestOtp(String phone) async {
    final json = await _apiClient.postJson('/auth/otp/request', {'phone': phone});
    return OtpRequestResponse.fromJson(json);
  }

  Future<AuthTokenResponse> verifyOtp({
    required String phone,
    required String otp,
    required String role,
    String? fullName,
  }) async {
    final payload = <String, dynamic>{
      'phone': phone,
      'otp': otp,
      'role': role,
      if (fullName != null && fullName.trim().isNotEmpty) 'full_name': fullName.trim(),
    };
    final json = await _apiClient.postJson('/auth/otp/verify', payload);
    return AuthTokenResponse.fromJson(json);
  }

  Future<UserApiModel> fetchMe() async {
    final json = await _apiClient.getJson('/auth/me');
    return UserApiModel.fromJson(json);
  }

  Future<UserApiModel> updateMe({
    String? fullName,
    String? role,
    String? defaultPincode,
  }) async {
    final payload = <String, dynamic>{
      if (fullName != null) 'full_name': fullName,
      if (role != null) 'role': role,
      if (defaultPincode != null) 'default_pincode': defaultPincode,
    };
    final json = await _apiClient.patchJson('/auth/me', payload);
    return UserApiModel.fromJson(json);
  }
}
