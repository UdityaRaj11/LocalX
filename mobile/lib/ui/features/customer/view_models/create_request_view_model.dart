import 'package:flutter/foundation.dart';
import 'package:image_picker/image_picker.dart';

import '../../../../core/network/api_client.dart';
import '../../../../data/repositories/request_repository.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../../../domain/models/service_request.dart';

class AttachedPhoto {
  const AttachedPhoto({
    required this.filename,
    required this.bytes,
    required this.mimeType,
  });

  final String filename;
  final Uint8List bytes;
  final String mimeType;
}

typedef ImagePickerCallback = Future<List<AttachedPhoto>> Function(int remainingSlots);

class CreateRequestViewModel extends ChangeNotifier {
  CreateRequestViewModel({
    required RequestRepository requestRepository,
    required PincodeCluster initialPincode,
    ServiceCategory? initialCategory,
    ImagePickerCallback? customImagePicker,
  })  : _requestRepository = requestRepository,
        _pincodeCluster = initialPincode,
        _categoryHint = initialCategory,
        _customImagePicker = customImagePicker;

  static const int maxPhotos = 3;

  final RequestRepository _requestRepository;
  final ImagePickerCallback? _customImagePicker;

  PincodeCluster _pincodeCluster;
  PincodeCluster get pincodeCluster => _pincodeCluster;

  ServiceCategory? _categoryHint;
  ServiceCategory? get categoryHint => _categoryHint;

  final List<AttachedPhoto> _photos = [];
  List<AttachedPhoto> get photos => List.unmodifiable(_photos);

  RequestAnalysisResult? _analysis;
  RequestAnalysisResult? get analysis => _analysis;

  bool _isAnalyzing = false;
  bool get isAnalyzing => _isAnalyzing;

  bool _isSubmitting = false;
  bool get isSubmitting => _isSubmitting;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  void setPincodeCluster(PincodeCluster value) {
    _pincodeCluster = value;
    notifyListeners();
  }

  void setCategoryHint(ServiceCategory? value) {
    _categoryHint = value;
    _analysis = null;
    notifyListeners();
  }

  void invalidateAnalysis() {
    if (_analysis != null) {
      _analysis = null;
      notifyListeners();
    }
  }

  Future<void> pickPhotos() async {
    final remaining = maxPhotos - _photos.length;
    if (remaining <= 0) {
      _errorMessage = 'You can attach up to $maxPhotos photos per request.';
      notifyListeners();
      return;
    }

    _errorMessage = null;
    try {
      List<AttachedPhoto> picked;
      if (_customImagePicker != null) {
        picked = await _customImagePicker(remaining);
      } else {
        final picker = ImagePicker();
        final files = await picker.pickMultiImage(
          maxWidth: 1280,
          maxHeight: 1280,
          imageQuality: 70,
          limit: remaining,
        );
        picked = [];
        for (final file in files.take(remaining)) {
          final bytes = await file.readAsBytes();
          final lower = file.name.toLowerCase();
          final mimeType = lower.endsWith('.png')
              ? 'image/png'
              : lower.endsWith('.webp')
                  ? 'image/webp'
                  : 'image/jpeg';
          picked.add(
            AttachedPhoto(
              filename: file.name,
              bytes: bytes,
              mimeType: mimeType,
            ),
          );
        }
      }

      if (picked.isNotEmpty) {
        _photos.addAll(picked.take(remaining));
        notifyListeners();
      }
    } catch (e) {
      _errorMessage = 'Could not attach photo: $e';
      notifyListeners();
    }
  }

  void removePhotoAt(int index) {
    if (index >= 0 && index < _photos.length) {
      _photos.removeAt(index);
      notifyListeners();
    }
  }

  Future<bool> analyzeDescription(String description) async {
    final trimmed = description.trim();
    if (trimmed.length < 5) {
      _errorMessage = 'Please describe your issue in at least a few words.';
      notifyListeners();
      return false;
    }

    _isAnalyzing = true;
    _errorMessage = null;
    notifyListeners();
    try {
      _analysis = await _requestRepository.analyzeRequest(
        description: trimmed,
        pincodeCluster: _pincodeCluster,
        categoryHint: _categoryHint,
      );
      if (_analysis!.category != null) {
        _categoryHint = _analysis!.category;
      }
      return true;
    } catch (e) {
      _errorMessage = e.toString();
      return false;
    } finally {
      _isAnalyzing = false;
      notifyListeners();
    }
  }

  Future<SubmittedServiceRequest?> submitRequest({
    required String addressText,
    required String description,
  }) async {
    final analysis = _analysis;
    if (analysis == null || !analysis.isSupported || analysis.category == null) {
      _errorMessage = 'Please run AI Estimate on a valid Electrician or Plumber issue first.';
      notifyListeners();
      return null;
    }

    final cleanAddress = addressText.trim();
    if (cleanAddress.length < 5) {
      _errorMessage = 'Please enter your flat/house number and street in Jamshedpur.';
      notifyListeners();
      return null;
    }

    _isSubmitting = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final uploadItems = _photos
          .map(
            (p) => MultipartUploadItem(
              filename: p.filename,
              bytes: p.bytes,
              mimeType: p.mimeType,
            ),
          )
          .toList();

      return await _requestRepository.submitRequest(
        category: analysis.category!,
        pincodeCluster: _pincodeCluster,
        addressText: cleanAddress,
        description: description.trim(),
        analysis: analysis,
        images: uploadItems,
      );
    } catch (e) {
      _errorMessage = e.toString();
      return null;
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }
}
