import '../../core/network/api_client.dart';
import '../../core/storage/token_storage.dart';
import '../../domain/models/pilot_constants.dart';
import '../../domain/models/user.dart';
import '../models/auth_models.dart';
import '../services/auth_service.dart';

class AuthRepository {
  AuthRepository({
    required AuthService authService,
    required ApiClient apiClient,
    required TokenStorage tokenStorage,
  })  : _authService = authService,
        _apiClient = apiClient,
        _tokenStorage = tokenStorage;

  final AuthService _authService;
  final ApiClient _apiClient;
  final TokenStorage _tokenStorage;

  Future<OtpRequestResponse> requestOtp(String phone) {
    return _authService.requestOtp(phone);
  }

  Future<User> verifyOtp({
    required String phone,
    required String otp,
    required UserRoleMode roleMode,
    String? fullName,
  }) async {
    final response = await _authService.verifyOtp(
      phone: phone,
      otp: otp,
      role: roleMode.apiValue,
      fullName: fullName,
    );
    _apiClient.setAuthToken(response.accessToken);
    await _tokenStorage.writeToken(response.accessToken);
    return response.user.toDomain();
  }

  Future<User?> restoreSession() async {
    final token = await _tokenStorage.readToken();
    if (token == null || token.isEmpty) {
      return null;
    }
    _apiClient.setAuthToken(token);
    try {
      final apiUser = await _authService.fetchMe();
      return apiUser.toDomain();
    } catch (_) {
      await logout();
      return null;
    }
  }

  Future<User> updateProfile({
    String? fullName,
    UserRoleMode? roleMode,
    PincodeCluster? defaultPincode,
  }) async {
    final apiUser = await _authService.updateMe(
      fullName: fullName,
      role: roleMode?.apiValue,
      defaultPincode: defaultPincode?.code,
    );
    return apiUser.toDomain();
  }

  Future<void> logout() async {
    _apiClient.setAuthToken(null);
    await _tokenStorage.clearToken();
  }
}
