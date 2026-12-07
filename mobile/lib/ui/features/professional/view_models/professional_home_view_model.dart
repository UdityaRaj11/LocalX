import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../../core/network/api_client.dart';
import '../../../../data/repositories/booking_repository.dart';
import '../../../../data/repositories/professional_repository.dart';
import '../../../../data/services/notification_ws_service.dart';
import '../../../../domain/models/job_booking.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../../../domain/models/professional_profile.dart';

enum ProTab { feed, myJobs, profile }

class ProfessionalHomeViewModel extends ChangeNotifier {
  ProfessionalHomeViewModel({
    required ProfessionalRepository repository,
    required BookingRepository bookingRepository,
    NotificationWsService? notificationWsService,
  })  : _repository = repository,
        _bookingRepository = bookingRepository {
    if (notificationWsService != null) {
      _wsSub = notificationWsService.events.listen(_handleWsEvent);
    }
  }

  final ProfessionalRepository _repository;
  final BookingRepository _bookingRepository;
  StreamSubscription<NotificationEvent>? _wsSub;

  ProTab _activeTab = ProTab.feed;
  ProTab get activeTab => _activeTab;

  ProfessionalProfile? _profile;
  ProfessionalProfile? get profile => _profile;

  bool _feedEligible = false;
  bool get feedEligible => _feedEligible;

  String? _eligibilityReason;
  String? get eligibilityReason => _eligibilityReason;

  List<BroadcastJobItem> _feedJobs = const [];
  List<BroadcastJobItem> get feedJobs => _feedJobs;

  List<AssignedJobBooking> _assignedJobs = const [];
  List<AssignedJobBooking> get assignedJobs => _assignedJobs;

  List<AppNotificationItem> _notifications = const [];
  List<AppNotificationItem> get notifications => _notifications;

  int _unreadCount = 0;
  int get unreadCount => _unreadCount;

  String? _ntfyTopic;
  String? get ntfyTopic => _ntfyTopic;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _isRefreshingFeed = false;
  bool get isRefreshingFeed => _isRefreshingFeed;

  bool _isSaving = false;
  bool get isSaving => _isSaving;

  String? _acceptingBookingId;
  String? get acceptingBookingId => _acceptingBookingId;

  String? _updatingBookingId;
  String? get updatingBookingId => _updatingBookingId;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  String? _statusMessage;
  String? get statusMessage => _statusMessage;

  ServiceCategory _category = ServiceCategory.electrician;
  ServiceCategory get category => _category;

  PincodeCluster _pincodeCluster = PincodeCluster.bistupurSakchi;
  PincodeCluster get pincodeCluster => _pincodeCluster;

  void setActiveTab(ProTab tab) {
    _activeTab = tab;
    notifyListeners();
  }

  void setCategory(ServiceCategory value) {
    _category = value;
    notifyListeners();
  }

  void setPincodeCluster(PincodeCluster value) {
    _pincodeCluster = value;
    notifyListeners();
  }

  void _handleWsEvent(NotificationEvent event) {
    if (event.eventType == 'NEW_JOB_BROADCAST') {
      _statusMessage = event.title ?? 'New job broadcasted in your area!';
      refreshFeedAndJobs();
    } else if (event.eventType == 'JOB_TAKEN' && event.bookingId != null) {
      _feedJobs = _feedJobs
          .where((j) => j.bookingId != event.bookingId)
          .toList();
      notifyListeners();
    }
  }

  Future<void> loadProfile() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      _profile = await _repository.getMyProfile();
      if (_profile != null) {
        _category = _profile!.category;
        _pincodeCluster = _profile!.pincodeCluster;
        await _loadFeedAndNotifications();
      } else {
        _activeTab = ProTab.profile;
      }
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> refreshFeedAndJobs({bool clearError = true}) async {
    if (_profile == null) {
      return;
    }
    _isRefreshingFeed = true;
    if (clearError) {
      _errorMessage = null;
    }
    notifyListeners();
    try {
      await _loadFeedAndNotifications();
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _isRefreshingFeed = false;
      notifyListeners();
    }
  }

  Future<void> _loadFeedAndNotifications() async {
    final results = await Future.wait([
      _bookingRepository.getJobFeed(),
      _bookingRepository.getMyJobs(),
      _bookingRepository.getMyNotifications(),
    ]);

    final feedState = results[0] as BroadcastFeedState;
    _feedEligible = feedState.eligible;
    _eligibilityReason = feedState.eligibilityReason;
    _feedJobs = feedState.items;

    _assignedJobs = results[1] as List<AssignedJobBooking>;

    final notifResult = results[2] as NotificationFeedResult;
    _notifications = notifResult.items;
    _unreadCount = notifResult.unreadCount;
    _ntfyTopic = notifResult.ntfyTopic;
  }

  Future<bool> saveProfile({
    String? localityName,
    required int experienceYears,
    String? bio,
  }) async {
    _isSaving = true;
    _errorMessage = null;
    _statusMessage = null;
    notifyListeners();
    try {
      _profile = await _repository.saveProfile(
        category: _category,
        pincodeCluster: _pincodeCluster,
        localityName: localityName,
        experienceYears: experienceYears,
        bio: bio,
      );
      _statusMessage = 'Professional profile saved.';
      await _loadFeedAndNotifications();
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _isSaving = false;
      notifyListeners();
    }
  }

  Future<void> toggleAvailability(bool value) async {
    _isSaving = true;
    _errorMessage = null;
    _statusMessage = null;
    notifyListeners();
    try {
      _profile = await _repository.setAvailability(value);
      _statusMessage = value
          ? 'You are now Online and will receive job broadcasts.'
          : 'You are now Offline.';
      await _loadFeedAndNotifications();
    } catch (e) {
      _errorMessage = e.toString();
    } finally {
      _isSaving = false;
      notifyListeners();
    }
  }

  Future<bool> acceptJob(String bookingId) async {
    _acceptingBookingId = bookingId;
    _errorMessage = null;
    _statusMessage = null;
    notifyListeners();
    try {
      final accepted = await _bookingRepository.acceptJob(bookingId);
      _feedJobs = _feedJobs.where((j) => j.bookingId != bookingId).toList();
      _assignedJobs = [accepted, ..._assignedJobs];
      _statusMessage = 'Job accepted! Customer address & phone unlocked.';
      _activeTab = ProTab.myJobs;
      return true;
    } on ApiException catch (e) {
      if (e.statusCode == 409) {
        _errorMessage = 'Job was already accepted by another professional.';
        await refreshFeedAndJobs(clearError: false);
      } else {
        _errorMessage = e.message;
      }
      return false;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _acceptingBookingId = null;
      notifyListeners();
    }
  }

  void _replaceAssignedBooking(AssignedJobBooking updated) {
    _assignedJobs = _assignedJobs
        .map((b) => b.bookingId == updated.bookingId ? updated : b)
        .toList();
  }

  Future<bool> advanceJobStatus(
    String bookingId,
    String targetStatus, {
    int? finalAmountInr,
    bool? paymentConfirmed,
    String? note,
  }) async {
    _updatingBookingId = bookingId;
    _errorMessage = null;
    _statusMessage = null;
    notifyListeners();
    try {
      final updated = await _bookingRepository.updateStatus(
        bookingId,
        status: targetStatus,
        finalAmountInr: finalAmountInr,
        paymentConfirmed: paymentConfirmed,
        note: note,
      );
      _replaceAssignedBooking(updated);
      _statusMessage = 'Booking updated to ${updated.status}.';
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _updatingBookingId = null;
      notifyListeners();
    }
  }

  Future<bool> confirmJobPayment(
    String bookingId, {
    int? finalAmountInr,
  }) async {
    _updatingBookingId = bookingId;
    _errorMessage = null;
    _statusMessage = null;
    notifyListeners();
    try {
      final updated = await _bookingRepository.confirmPayment(
        bookingId,
        finalAmountInr: finalAmountInr,
      );
      _replaceAssignedBooking(updated);
      _statusMessage = 'Payment confirmed and booking closed.';
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _updatingBookingId = null;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _wsSub?.cancel();
    super.dispose();
  }
}
