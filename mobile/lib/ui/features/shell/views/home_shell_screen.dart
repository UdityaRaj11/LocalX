import 'package:flutter/material.dart';

import '../../../../data/repositories/booking_repository.dart';
import '../../../../data/repositories/professional_repository.dart';
import '../../../../data/repositories/request_repository.dart';
import '../../../../data/services/notification_ws_service.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../auth/view_models/auth_view_model.dart';
import '../../customer/view_models/customer_home_view_model.dart';
import '../../customer/views/customer_home_screen.dart';
import '../../professional/view_models/professional_home_view_model.dart';
import '../../professional/views/professional_home_screen.dart';

class HomeShellScreen extends StatefulWidget {
  const HomeShellScreen({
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
  State<HomeShellScreen> createState() => _HomeShellScreenState();
}

class _HomeShellScreenState extends State<HomeShellScreen> {
  late final CustomerHomeViewModel _customerViewModel;
  late final ProfessionalHomeViewModel _professionalViewModel;

  @override
  void initState() {
    super.initState();
    _customerViewModel = CustomerHomeViewModel(
      authViewModel: widget.authViewModel,
      requestRepository: widget.requestRepository,
      bookingRepository: widget.bookingRepository,
    );
    _professionalViewModel = ProfessionalHomeViewModel(
      repository: widget.professionalRepository,
      bookingRepository: widget.bookingRepository,
      notificationWsService: widget.notificationWsService,
    );
  }

  @override
  void dispose() {
    _customerViewModel.dispose();
    _professionalViewModel.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.authViewModel,
      builder: (context, _) {
        final user = widget.authViewModel.user!;
        final isProMode = user.roleMode == UserRoleMode.professional;
        final nextMode =
            isProMode ? UserRoleMode.customer : UserRoleMode.professional;

        return Scaffold(
          appBar: AppBar(
            title: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'LocalX',
                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18),
                ),
                Text(
                  '${user.roleMode.label} • ${user.phone}',
                  style: const TextStyle(
                    fontSize: 12,
                    color: Color(0xFF6B7280),
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
            actions: [
              TextButton.icon(
                key: const Key('switch_role_button'),
                onPressed: widget.authViewModel.isLoading
                    ? null
                    : () => widget.authViewModel.switchRoleMode(nextMode),
                icon: Icon(
                  isProMode
                      ? Icons.home_repair_service_outlined
                      : Icons.engineering_outlined,
                  size: 18,
                ),
                label: Text(isProMode ? 'Customer' : 'Pro Mode'),
              ),
              IconButton(
                key: const Key('logout_button'),
                tooltip: 'Sign out',
                onPressed: () {
                  widget.notificationWsService?.disconnect();
                  widget.authViewModel.logout();
                },
                icon: const Icon(Icons.logout_rounded),
              ),
            ],
          ),
          body: isProMode
              ? ProfessionalHomeScreen(viewModel: _professionalViewModel)
              : CustomerHomeScreen(
                  viewModel: _customerViewModel,
                  requestRepository: widget.requestRepository,
                  bookingRepository: widget.bookingRepository,
                ),
        );
      },
    );
  }
}
