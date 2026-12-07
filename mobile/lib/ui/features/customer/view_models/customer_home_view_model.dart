import 'package:flutter/foundation.dart';

import '../../../../data/repositories/booking_repository.dart';
import '../../../../data/repositories/request_repository.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../../../domain/models/service_request.dart';
import '../../auth/view_models/auth_view_model.dart';

class CustomerHomeViewModel extends ChangeNotifier {
  CustomerHomeViewModel({
    required AuthViewModel authViewModel,
    required RequestRepository requestRepository,
    required BookingRepository bookingRepository,
  })  : _authViewModel = authViewModel,
        _requestRepository = requestRepository,
        _bookingRepository = bookingRepository {
    _selectedPincode =
        authViewModel.user?.defaultPincode ?? PincodeCluster.bistupurSakchi;
  }

  final AuthViewModel _authViewModel;
  final RequestRepository _requestRepository;
  final BookingRepository _bookingRepository;

  late PincodeCluster _selectedPincode;
  PincodeCluster get selectedPincode => _selectedPincode;

  ServiceCategory? _selectedCategory;
  ServiceCategory? get selectedCategory => _selectedCategory;

  List<SubmittedServiceRequest> _requests = const [];
  List<SubmittedServiceRequest> get requests => _requests;

  bool _isLoadingRequests = false;
  bool get isLoadingRequests => _isLoadingRequests;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadMyRequests() async {
    _isLoadingRequests = true;
    _errorMessage = null;
    notifyListeners();
    try {
      _requests = await _requestRepository.getMyRequests();
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _isLoadingRequests = false;
      notifyListeners();
    }
  }

  void addSubmittedRequest(SubmittedServiceRequest request) {
    _requests = [request, ..._requests];
    notifyListeners();
  }

  void applyRatingResult(
    String bookingId, {
    required int rating,
    String? feedback,
  }) {
    _requests = _requests
        .map(
          (r) => r.bookingId == bookingId
              ? r.copyWith(
                  customerRating: rating,
                  customerFeedback: feedback,
                )
              : r,
        )
        .toList();
    notifyListeners();
  }

  Future<bool> cancelRequest(String bookingId) async {
    _errorMessage = null;
    try {
      await _bookingRepository.updateStatus(
        bookingId,
        status: 'CANCELLED',
        note: 'Cancelled by customer',
      );
      _requests = _requests
          .map(
            (r) => r.bookingId == bookingId
                ? r.copyWith(status: 'CANCELLED')
                : r,
          )
          .toList();
      notifyListeners();
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<void> selectPincode(PincodeCluster pincode) async {
    _selectedPincode = pincode;
    notifyListeners();
    await _authViewModel.updateDefaultPincode(pincode);
  }

  void selectCategory(ServiceCategory category) {
    _selectedCategory = category;
    notifyListeners();
  }
}
