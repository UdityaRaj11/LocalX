import 'package:flutter/material.dart';

import '../../../../core/utils/contact_launcher.dart';
import '../../../../data/repositories/booking_repository.dart';
import '../../../../data/repositories/request_repository.dart';
import '../../../../domain/models/job_booking.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../../../domain/models/service_request.dart';
import '../../../core/widgets/status_banner.dart';
import '../view_models/create_request_view_model.dart';
import '../view_models/customer_home_view_model.dart';
import 'create_request_screen.dart';
import 'rate_booking_screen.dart';

class CustomerHomeScreen extends StatefulWidget {
  const CustomerHomeScreen({
    super.key,
    required this.viewModel,
    required this.requestRepository,
    required this.bookingRepository,
  });

  final CustomerHomeViewModel viewModel;
  final RequestRepository requestRepository;
  final BookingRepository bookingRepository;

  @override
  State<CustomerHomeScreen> createState() => _CustomerHomeScreenState();
}

class _CustomerHomeScreenState extends State<CustomerHomeScreen> {
  static const _cancellableStatuses = {
    'SUBMITTED',
    'BROADCASTING',
    'ACCEPTED',
    'ARRIVED',
  };

  @override
  void initState() {
    super.initState();
    widget.viewModel.loadMyRequests();
  }

  Future<void> _openCreateRequest({ServiceCategory? initialCategory}) async {
    final createVm = CreateRequestViewModel(
      requestRepository: widget.requestRepository,
      initialPincode: widget.viewModel.selectedPincode,
      initialCategory: initialCategory,
    );

    final created = await Navigator.of(context).push<SubmittedServiceRequest>(
      MaterialPageRoute(
        builder: (_) => CreateRequestScreen(viewModel: createVm),
      ),
    );
    createVm.dispose();

    if (created != null && mounted) {
      widget.viewModel.addSubmittedRequest(created);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Request submitted (${created.category.label} • ${created.pincodeCluster.code})',
          ),
        ),
      );
    }
  }

  Future<void> _openRatingScreen(SubmittedServiceRequest req) async {
    final rated = await Navigator.of(context).push<AssignedJobBooking>(
      MaterialPageRoute(
        builder: (_) => RateBookingScreen(
          request: req,
          bookingRepository: widget.bookingRepository,
        ),
      ),
    );
    if (rated != null && mounted && rated.customerRating != null) {
      widget.viewModel.applyRatingResult(
        req.bookingId,
        rating: rated.customerRating!,
        feedback: rated.customerFeedback,
      );
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Thanks for rating your service!')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        final theme = Theme.of(context);
        return RefreshIndicator(
          onRefresh: vm.loadMyRequests,
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Service Locality',
                  style: theme.textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 8),
                DropdownButtonFormField<PincodeCluster>(
                  key: const Key('customer_pincode_dropdown'),
                  value: vm.selectedPincode,
                  decoration: const InputDecoration(
                    prefixIcon: Icon(Icons.location_on_outlined),
                  ),
                  items: PincodeCluster.values
                      .map(
                        (p) => DropdownMenuItem(
                          value: p,
                          child: Text(p.label),
                        ),
                      )
                      .toList(),
                  onChanged: (value) {
                    if (value != null) {
                      vm.selectPincode(value);
                    }
                  },
                ),
                const SizedBox(height: 16),
                const StatusBanner(
                  title: '0% Commission Pilot • Direct UPI / Cash',
                  message:
                      'Standard on-site inspection fee estimate: ₹149 – ₹199. Pay the professional directly after completion.',
                  tone: BannerTone.info,
                ),
                const SizedBox(height: 16),
                FilledButton.icon(
                  key: const Key('new_ai_request_button'),
                  onPressed: () => _openCreateRequest(),
                  icon: const Icon(Icons.auto_awesome_outlined),
                  label: const Text('Describe Issue & Get AI Estimate'),
                ),
                const SizedBox(height: 20),
                Text(
                  'Choose a Service Category',
                  style: theme.textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 10),
                ...ServiceCategory.values.map((category) {
                  final isSelected = vm.selectedCategory == category;
                  final icon = category == ServiceCategory.electrician
                      ? Icons.electrical_services_rounded
                      : Icons.plumbing_rounded;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Card(
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                        side: BorderSide(
                          color: isSelected
                              ? theme.colorScheme.primary
                              : const Color(0xFFE5E7EB),
                          width: isSelected ? 1.8 : 1,
                        ),
                      ),
                      child: ListTile(
                        key: Key('category_card_${category.apiValue}'),
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 10,
                        ),
                        leading: CircleAvatar(
                          backgroundColor:
                              theme.colorScheme.primary.withValues(alpha: 0.1),
                          child: Icon(icon, color: theme.colorScheme.primary),
                        ),
                        title: Text(
                          category.label,
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                        subtitle: Text(category.subtitle),
                        trailing: const Icon(Icons.chevron_right_rounded),
                        onTap: () {
                          vm.selectCategory(category);
                          _openCreateRequest(initialCategory: category);
                        },
                      ),
                    ),
                  );
                }),
                const SizedBox(height: 12),
                Text(
                  'My Requests & Bookings',
                  style: theme.textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 8),
                if (vm.errorMessage != null)
                  StatusBanner(
                    message: vm.errorMessage!,
                    tone: BannerTone.error,
                  )
                else if (vm.isLoadingRequests)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 20),
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (vm.requests.isEmpty)
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Text(
                        'No requests submitted yet in ${vm.selectedPincode.code}. Tap a category above to create your first request.',
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: const Color(0xFF6B7280),
                        ),
                      ),
                    ),
                  )
                else
                  ...vm.requests.map(
                    (req) {
                      final hasProContact = req.professionalPhone != null &&
                          req.status != 'CANCELLED' &&
                          req.status != 'COMPLETED';
                      final canRate = req.status == 'COMPLETED' &&
                          req.customerRating == null;
                      final canCancel =
                          _cancellableStatuses.contains(req.status);

                      return Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: Card(
                          key: Key('customer_booking_card_${req.bookingId}'),
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  mainAxisAlignment:
                                      MainAxisAlignment.spaceBetween,
                                  children: [
                                    Text(
                                      '${req.category.label} • ${req.pincodeCluster.code}',
                                      style: const TextStyle(
                                        fontWeight: FontWeight.w700,
                                      ),
                                    ),
                                    Chip(
                                      visualDensity: VisualDensity.compact,
                                      label: Text(
                                        req.status,
                                        style: const TextStyle(fontSize: 12),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  req.aiSummary ?? req.description,
                                  style: theme.textTheme.bodyMedium,
                                ),
                                const SizedBox(height: 6),
                                Row(
                                  mainAxisAlignment:
                                      MainAxisAlignment.spaceBetween,
                                  children: [
                                    if (req.estimatedMinInr != null &&
                                        req.estimatedMaxInr != null)
                                      Text(
                                        'Est: ₹${req.estimatedMinInr} – ₹${req.estimatedMaxInr}',
                                        style: TextStyle(
                                          color: theme.colorScheme.primary,
                                          fontWeight: FontWeight.w700,
                                        ),
                                      ),
                                    if (req.imageUrls.isNotEmpty)
                                      Text(
                                        '${req.imageUrls.length} photo(s)',
                                        style:
                                            theme.textTheme.bodySmall?.copyWith(
                                          color: const Color(0xFF6B7280),
                                        ),
                                      ),
                                  ],
                                ),
                                if (req.professionalName != null) ...[
                                  const SizedBox(height: 6),
                                  Text(
                                    'Assigned Pro: ${req.professionalName}',
                                    style: theme.textTheme.bodySmall?.copyWith(
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ],
                                if (hasProContact) ...[
                                  const SizedBox(height: 10),
                                  Row(
                                    children: [
                                      Expanded(
                                        child: OutlinedButton.icon(
                                          key: Key(
                                            'cust_call_button_${req.bookingId}',
                                          ),
                                          onPressed: () =>
                                              ContactLauncher.callPhone(
                                            req.professionalPhone!,
                                          ),
                                          icon: const Icon(
                                            Icons.call_outlined,
                                            size: 18,
                                          ),
                                          label: const Text('Call Pro'),
                                        ),
                                      ),
                                      const SizedBox(width: 10),
                                      Expanded(
                                        child: OutlinedButton.icon(
                                          key: Key(
                                            'cust_whatsapp_button_${req.bookingId}',
                                          ),
                                          onPressed: () =>
                                              ContactLauncher.openWhatsApp(
                                            req.professionalPhone!,
                                            prefillText:
                                                'Hi ${req.professionalName ?? ''}, regarding my LocalX ${req.category.label} booking in ${req.pincodeCluster.code}.',
                                          ),
                                          icon: const Icon(
                                            Icons.chat_outlined,
                                            size: 18,
                                          ),
                                          label: const Text('WhatsApp'),
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                                if (canRate) ...[
                                  const SizedBox(height: 10),
                                  FilledButton.icon(
                                    key: Key(
                                      'rate_booking_button_${req.bookingId}',
                                    ),
                                    onPressed: () => _openRatingScreen(req),
                                    icon: const Icon(Icons.star_outline_rounded),
                                    label: const Text('Rate Service (1–5★)'),
                                  ),
                                ] else if (req.customerRating != null) ...[
                                  const SizedBox(height: 8),
                                  Text(
                                    'Your Rating: ${'★' * req.customerRating!} (${req.customerRating}/5)',
                                    style: const TextStyle(
                                      color: Color(0xFFB45309),
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ],
                                if (canCancel) ...[
                                  const SizedBox(height: 4),
                                  TextButton(
                                    key: Key(
                                      'cust_cancel_button_${req.bookingId}',
                                    ),
                                    onPressed: () =>
                                        vm.cancelRequest(req.bookingId),
                                    child: const Text('Cancel Request'),
                                  ),
                                ],
                              ],
                            ),
                          ),
                        ),
                      );
                    },
                  ),
              ],
            ),
          ),
        );
      },
    );
  }
}
