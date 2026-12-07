import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app.dart';
import 'core/config/app_config.dart';
import 'core/network/api_client.dart';
import 'core/storage/token_storage.dart';
import 'data/repositories/auth_repository.dart';
import 'data/repositories/booking_repository.dart';
import 'data/repositories/professional_repository.dart';
import 'data/repositories/request_repository.dart';
import 'data/services/auth_service.dart';
import 'data/services/booking_service.dart';
import 'data/services/notification_ws_service.dart';
import 'data/services/professional_service.dart';
import 'data/services/request_service.dart';
import 'ui/features/auth/view_models/auth_view_model.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  TokenStorage tokenStorage;
  try {
    final prefs = await SharedPreferences.getInstance();
    tokenStorage = PrefsTokenStorage(prefs);
  } catch (_) {
    tokenStorage = InMemoryTokenStorage();
  }

  final apiClient = ApiClient(baseUrl: AppConfig.apiBaseUrl);
  final authService = AuthService(apiClient: apiClient);
  final professionalService = ProfessionalService(apiClient: apiClient);
  final requestService = RequestService(apiClient: apiClient);
  final bookingService = BookingService(apiClient: apiClient);
  final notificationWsService = NotificationWsService(
    apiBaseUrl: AppConfig.apiBaseUrl,
  );

  final authRepository = AuthRepository(
    authService: authService,
    apiClient: apiClient,
    tokenStorage: tokenStorage,
  );
  final professionalRepository = ProfessionalRepository(
    service: professionalService,
  );
  final requestRepository = RequestRepository(
    service: requestService,
  );
  final bookingRepository = BookingRepository(
    service: bookingService,
  );

  final authViewModel = AuthViewModel(authRepository: authRepository);
  await authViewModel.initialize();
  if (authViewModel.user != null && apiClient.authToken != null) {
    notificationWsService.connect(apiClient.authToken!);
  }
  authViewModel.addListener(() {
    final token = apiClient.authToken;
    if (authViewModel.user != null && token != null && token.isNotEmpty) {
      notificationWsService.connect(token);
    } else if (authViewModel.user == null) {
      notificationWsService.disconnect();
    }
  });

  runApp(
    LocalXApp(
      authViewModel: authViewModel,
      professionalRepository: professionalRepository,
      requestRepository: requestRepository,
      bookingRepository: bookingRepository,
      notificationWsService: notificationWsService,
    ),
  );
}
