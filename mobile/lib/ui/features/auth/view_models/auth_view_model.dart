import 'package:flutter/foundation.dart';

import '../../../../data/repositories/auth_repository.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../../../domain/models/user.dart';

class AuthViewModel extends ChangeNotifier {
  AuthViewModel({required AuthRepository authRepository})
      : _authRepository = authRepository;

  final AuthRepository _authRepository;

  User? _user;
  User? get user => _user;

  bool _isInitializing = true;
  bool get isInitializing => _isInitializing;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _otpSent = false;
  bool get otpSent => _otpSent;

  String? _pendingPhone;
  String? get pendingPhone => _pendingPhone;

  String? _devOtp;
  String? get devOtp => _devOtp;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  UserRoleMode _selectedLoginMode = UserRoleMode.customer;
  UserRoleMode get selectedLoginMode => _selectedLoginMode;

  void setSelectedLoginMode(UserRoleMode mode) {
    _selectedLoginMode = mode;
    notifyListeners();
  }

  Future<void> initialize() async {
    _isInitializing = true;
    notifyListeners();
    try {
      _user = await _authRepository.restoreSession();
    } finally {
      _isInitializing = false;
      notifyListeners();
    }
  }

  Future<bool> requestOtp(String phone) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final response = await _authRepository.requestOtp(phone);
      _otpSent = true;
      _pendingPhone = response.phone;
      _devOtp = response.devOtp;
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> verifyOtp({
    required String otp,
    String? fullName,
  }) async {
    final phone = _pendingPhone;
    if (phone == null) {
      _errorMessage = 'Please request an OTP first.';
      notifyListeners();
      return false;
    }

    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      _user = await _authRepository.verifyOtp(
        phone: phone,
        otp: otp,
        roleMode: _selectedLoginMode,
        fullName: fullName,
      );
      _otpSent = false;
      _devOtp = null;
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void resetOtpFlow() {
    _otpSent = false;
    _pendingPhone = null;
    _devOtp = null;
    _errorMessage = null;
    notifyListeners();
  }

  Future<void> switchRoleMode(UserRoleMode newMode) async {
    if (_user == null || _user!.roleMode == newMode) {
      return;
    }
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      _user = await _authRepository.updateProfile(roleMode: newMode);
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> updateDefaultPincode(PincodeCluster pincode) async {
    if (_user == null) {
      return;
    }
    try {
      _user = await _authRepository.updateProfile(defaultPincode: pincode);
      notifyListeners();
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
    }
  }

  Future<void> logout() async {
    await _authRepository.logout();
    _user = null;
    _otpSent = false;
    _pendingPhone = null;
    _devOtp = null;
    _errorMessage = null;
    notifyListeners();
  }
}
