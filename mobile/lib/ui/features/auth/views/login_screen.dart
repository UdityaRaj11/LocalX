import 'package:flutter/material.dart';

import '../../../../domain/models/pilot_constants.dart';
import '../../../core/widgets/status_banner.dart';
import '../view_models/auth_view_model.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.viewModel});

  final AuthViewModel viewModel;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phoneController = TextEditingController();
  final _otpController = TextEditingController();
  final _nameController = TextEditingController();

  @override
  void dispose() {
    _phoneController.dispose();
    _otpController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        final theme = Theme.of(context);

        return Scaffold(
          body: SafeArea(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: theme.colorScheme.primary,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: const Icon(
                          Icons.handyman_rounded,
                          color: Colors.white,
                          size: 26,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'LocalX',
                            style: theme.textTheme.headlineSmall?.copyWith(
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                          Text(
                            'Jamshedpur Pilot • 831001 & 831005',
                            style: theme.textTheme.bodySmall?.copyWith(
                              color: const Color(0xFF6B7280),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 28),
                  Text(
                    vm.otpSent ? 'Verify OTP' : 'Sign in with mobile number',
                    style: theme.textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    vm.otpSent
                        ? 'Enter the 6-digit code sent to ${vm.pendingPhone}.'
                        : 'Trusted electricians & plumbers in Bistupur, Sakchi, Kadma & Sonari.',
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: const Color(0xFF4B5563),
                    ),
                  ),
                  const SizedBox(height: 20),
                  Text(
                    'Continue as',
                    style: theme.textTheme.labelLarge?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 8),
                  SegmentedButton<UserRoleMode>(
                    segments: const [
                      ButtonSegment(
                        value: UserRoleMode.customer,
                        label: Text('Customer'),
                        icon: Icon(Icons.home_repair_service_outlined),
                      ),
                      ButtonSegment(
                        value: UserRoleMode.professional,
                        label: Text('Professional'),
                        icon: Icon(Icons.engineering_outlined),
                      ),
                    ],
                    selected: {vm.selectedLoginMode},
                    onSelectionChanged: vm.isLoading
                        ? null
                        : (selection) => vm.setSelectedLoginMode(selection.first),
                  ),
                  const SizedBox(height: 20),
                  if (vm.errorMessage != null) ...[
                    StatusBanner(
                      message: vm.errorMessage!,
                      tone: BannerTone.error,
                    ),
                    const SizedBox(height: 16),
                  ],
                  if (!vm.otpSent) ...[
                    TextField(
                      key: const Key('phone_input'),
                      controller: _phoneController,
                      keyboardType: TextInputType.phone,
                      enabled: !vm.isLoading,
                      decoration: const InputDecoration(
                        labelText: 'Mobile Number',
                        hintText: '10-digit number (e.g. 9876543210)',
                        prefixText: '+91 ',
                      ),
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      key: const Key('request_otp_button'),
                      onPressed: vm.isLoading
                          ? null
                          : () => vm.requestOtp(_phoneController.text),
                      child: vm.isLoading
                          ? const SizedBox(
                              height: 20,
                              width: 20,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Text('Send OTP'),
                    ),
                  ] else ...[
                    if (vm.devOtp != null) ...[
                      StatusBanner(
                        title: 'Development OTP',
                        message: 'Test code: ${vm.devOtp}',
                        tone: BannerTone.info,
                        trailing: TextButton(
                          onPressed: () {
                            _otpController.text = vm.devOtp!;
                          },
                          child: const Text('Autofill'),
                        ),
                      ),
                      const SizedBox(height: 16),
                    ],
                    TextField(
                      key: const Key('name_input'),
                      controller: _nameController,
                      textCapitalization: TextCapitalization.words,
                      enabled: !vm.isLoading,
                      decoration: const InputDecoration(
                        labelText: 'Your Name (optional on repeat login)',
                        hintText: 'e.g. Amit Verma',
                      ),
                    ),
                    const SizedBox(height: 14),
                    TextField(
                      key: const Key('otp_input'),
                      controller: _otpController,
                      keyboardType: TextInputType.number,
                      maxLength: 6,
                      enabled: !vm.isLoading,
                      decoration: const InputDecoration(
                        labelText: '6-digit OTP',
                        hintText: 'Enter OTP',
                        counterText: '',
                      ),
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      key: const Key('verify_otp_button'),
                      onPressed: vm.isLoading
                          ? null
                          : () => vm.verifyOtp(
                                otp: _otpController.text.trim(),
                                fullName: _nameController.text,
                              ),
                      child: vm.isLoading
                          ? const SizedBox(
                              height: 20,
                              width: 20,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Text('Verify & Continue'),
                    ),
                    const SizedBox(height: 10),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        TextButton(
                          onPressed: vm.isLoading ? null : vm.resetOtpFlow,
                          child: const Text('Change number'),
                        ),
                        TextButton(
                          onPressed: vm.isLoading
                              ? null
                              : () => vm.requestOtp(vm.pendingPhone ?? ''),
                          child: const Text('Resend OTP'),
                        ),
                      ],
                    ),
                  ],
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}
