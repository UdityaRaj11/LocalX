import 'package:flutter/material.dart';

import 'core/theme/app_theme.dart';
import 'data/repositories/booking_repository.dart';
import 'data/repositories/professional_repository.dart';
import 'data/repositories/request_repository.dart';
import 'data/services/notification_ws_service.dart';
import 'ui/features/auth/view_models/auth_view_model.dart';
import 'ui/features/auth/views/login_screen.dart';
import 'ui/features/shell/views/home_shell_screen.dart';

class LocalXApp extends StatelessWidget {
  const LocalXApp({
    super.key,
    required this.authViewModel,
    required this.professionalRepository,
    required this.requestRepository,
    required this.bookingRepository,
    this.notificationWsService,
  });

  final AuthViewModel authViewModel;
  final ProfessionalRepository professionalRepository;
  final RequestRepository requestRepository;
  final BookingRepository bookingRepository;
  final NotificationWsService? notificationWsService;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'LocalX',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light(),
      home: ListenableBuilder(
        listenable: authViewModel,
        builder: (context, _) {
          if (authViewModel.isInitializing) {
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          }

          if (authViewModel.user == null) {
            return LoginScreen(viewModel: authViewModel);
          }

          return HomeShellScreen(
            authViewModel: authViewModel,
            professionalRepository: professionalRepository,
            requestRepository: requestRepository,
            bookingRepository: bookingRepository,
            notificationWsService: notificationWsService,
          );
        },
      ),
    );
  }
}
