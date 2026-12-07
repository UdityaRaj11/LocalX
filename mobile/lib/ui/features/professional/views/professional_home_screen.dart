import 'package:flutter/material.dart';

import '../../../../core/utils/contact_launcher.dart';
import '../../../../domain/models/job_booking.dart';
import '../../../../domain/models/pilot_constants.dart';
import '../../../core/widgets/status_banner.dart';
import '../view_models/professional_home_view_model.dart';

class ProfessionalHomeScreen extends StatefulWidget {
  const ProfessionalHomeScreen({super.key, required this.viewModel});

  final ProfessionalHomeViewModel viewModel;

  @override
  State<ProfessionalHomeScreen> createState() => _ProfessionalHomeScreenState();
}

class _ProfessionalHomeScreenState extends State<ProfessionalHomeScreen> {
  final _localityController = TextEditingController();
  final _experienceController = TextEditingController(text: '2');
  final _bioController = TextEditingController();
  bool _hydratedForm = false;

  @override
  void initState() {
    super.initState();
    widget.viewModel.loadProfile();
  }

  @override
  void dispose() {
    _localityController.dispose();
    _experienceController.dispose();
    _bioController.dispose();
    super.dispose();
  }

  void _syncControllersIfNeeded() {
    final profile = widget.viewModel.profile;
    if (profile != null && !_hydratedForm) {
      _localityController.text = profile.localityName ?? '';
      _experienceController.text = profile.experienceYears.toString();
      _bioController.text = profile.bio ?? '';
      _hydratedForm = true;
    }
  }

  Future<int?> _promptFinalAmount(
    BuildContext context,
    AssignedJobBooking job,
  ) {
    final defaultAmount = job.estimatedMinInr ?? 199;
    return showDialog<int?>(
      context: context,
      builder: (_) => _ConfirmAmountDialog(initialAmount: defaultAmount),
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        final theme = Theme.of(context);

        if (vm.isLoading) {
          return const Center(child: CircularProgressIndicator());
        }

        _syncControllersIfNeeded();
        final profile = vm.profile;

        return RefreshIndicator(
          onRefresh: vm.refreshFeedAndJobs,
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (profile == null)
                  const StatusBanner(
                    title: 'Complete Your Professional Onboarding',
                    message:
                        'Select your trade (Electrician or Plumber) and Jamshedpur pincode cluster to join the pilot.',
                    tone: BannerTone.info,
                  )
                else if (profile.isVerified)
                  StatusBanner(
                    title: 'Verified LocalX Professional',
                    message: profile.isAvailable
                        ? 'Online for ${profile.category.label} broadcasts in ${profile.pincodeCluster.code}.'
                        : 'Verified! Switch Online below or in Profile to receive live job broadcasts.',
                    tone: BannerTone.success,
                  )
                else
                  const StatusBanner(
                    title: 'Pending Verification',
                    message:
                        'Manual ID verification & 10-minute safety interview are required before you can accept live jobs.',
                    tone: BannerTone.warning,
                  ),
                const SizedBox(height: 12),
                if (vm.errorMessage != null) ...[
                  StatusBanner(
                    message: vm.errorMessage!,
                    tone: BannerTone.error,
                  ),
                  const SizedBox(height: 12),
                ],
                if (vm.statusMessage != null) ...[
                  StatusBanner(
                    message: vm.statusMessage!,
                    tone: BannerTone.success,
                  ),
                  const SizedBox(height: 12),
                ],
                if (profile != null) ...[
                  SegmentedButton<ProTab>(
                    segments: [
                      ButtonSegment(
                        value: ProTab.feed,
                        label: Text('Job Feed (${vm.feedJobs.length})'),
                        icon: const Icon(Icons.campaign_outlined),
                      ),
                      ButtonSegment(
                        value: ProTab.myJobs,
                        label: Text('My Jobs (${vm.assignedJobs.length})'),
                        icon: const Icon(Icons.assignment_turned_in_outlined),
                      ),
                      const ButtonSegment(
                        value: ProTab.profile,
                        label: Text('Profile'),
                        icon: Icon(Icons.person_outline),
                      ),
                    ],
                    selected: {vm.activeTab},
                    onSelectionChanged: (selection) =>
                        vm.setActiveTab(selection.first),
                  ),
                  const SizedBox(height: 14),
                ],
                if (profile == null || vm.activeTab == ProTab.profile)
                  _buildProfileSection(context, vm, theme)
                else if (vm.activeTab == ProTab.feed)
                  _buildJobFeedSection(context, vm, theme)
                else
                  _buildMyJobsSection(context, vm, theme),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildJobFeedSection(
    BuildContext context,
    ProfessionalHomeViewModel vm,
    ThemeData theme,
  ) {
    final profile = vm.profile!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Card(
          child: SwitchListTile(
            key: const Key('pro_availability_switch'),
            title: Text(
              profile.isAvailable ? 'Online • Accepting Jobs' : 'Offline',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            subtitle: Text(
              profile.isVerified
                  ? 'Category: ${profile.category.label} • ${profile.pincodeCluster.code}'
                  : 'Availability unlocks once verified by LocalX operator.',
            ),
            value: profile.isAvailable,
            onChanged: vm.isSaving ? null : vm.toggleAvailability,
          ),
        ),
        const SizedBox(height: 12),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Open Broadcasts',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            TextButton.icon(
              key: const Key('refresh_feed_button'),
              onPressed: vm.isRefreshingFeed ? null : vm.refreshFeedAndJobs,
              icon: const Icon(Icons.refresh, size: 18),
              label: const Text('Refresh'),
            ),
          ],
        ),
        const SizedBox(height: 6),
        if (!vm.feedEligible)
          StatusBanner(
            title: vm.eligibilityReason == 'PENDING_VERIFICATION'
                ? 'Verification Required'
                : 'You Are Offline',
            message: vm.eligibilityReason == 'PENDING_VERIFICATION'
                ? 'Live job broadcasts appear here after your ID & safety check is approved.'
                : 'Turn on the Online switch above to receive and accept jobs in ${profile.pincodeCluster.code}.',
            tone: BannerTone.warning,
          )
        else if (vm.isRefreshingFeed && vm.feedJobs.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 24),
            child: Center(child: CircularProgressIndicator()),
          )
        else if (vm.feedJobs.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Text(
                'No open ${profile.category.label.toLowerCase()} jobs in ${profile.pincodeCluster.code} right now. Real-time WebSocket & free ntfy alerts are active.',
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: const Color(0xFF6B7280),
                ),
              ),
            ),
          )
        else
          ...vm.feedJobs.map((job) {
            final isAcceptingThis = vm.acceptingBookingId == job.bookingId;
            return Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Card(
                key: Key('feed_job_card_${job.bookingId}'),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Chip(
                            visualDensity: VisualDensity.compact,
                            label: Text(
                              '${job.category.label} • ${job.pincodeCluster.code}',
                              style: const TextStyle(
                                fontWeight: FontWeight.w700,
                                fontSize: 12,
                              ),
                            ),
                          ),
                          if (job.estimatedMinInr != null &&
                              job.estimatedMaxInr != null)
                            Text(
                              'Est: ₹${job.estimatedMinInr} – ₹${job.estimatedMaxInr}',
                              style: TextStyle(
                                color: theme.colorScheme.primary,
                                fontWeight: FontWeight.w800,
                                fontSize: 15,
                              ),
                            ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        job.summary,
                        style: theme.textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        'Locality: ${job.localityLabel}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: const Color(0xFF4B5563),
                        ),
                      ),
                      if (job.imageUrls.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Text(
                          '${job.imageUrls.length} customer photo(s) attached',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: const Color(0xFF6B7280),
                          ),
                        ),
                      ],
                      const SizedBox(height: 14),
                      FilledButton.icon(
                        key: Key('accept_job_button_${job.bookingId}'),
                        onPressed: vm.acceptingBookingId != null
                            ? null
                            : () => vm.acceptJob(job.bookingId),
                        icon: isAcceptingThis
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: Colors.white,
                                ),
                              )
                            : const Icon(Icons.check_circle_outline),
                        label: Text(
                          isAcceptingThis ? 'Claiming Job...' : 'Accept Job',
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          }),
      ],
    );
  }

  Widget _buildMyJobsSection(
    BuildContext context,
    ProfessionalHomeViewModel vm,
    ThemeData theme,
  ) {
    if (vm.assignedJobs.isEmpty) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Text(
            'You have not accepted any jobs yet. Check the Job Feed tab for open requests.',
            style: theme.textTheme.bodyMedium?.copyWith(
              color: const Color(0xFF6B7280),
            ),
          ),
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: vm.assignedJobs.map((job) {
        final isUpdating = vm.updatingBookingId == job.bookingId;
        final isActive =
            job.status != 'COMPLETED' && job.status != 'CANCELLED';

        return Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Card(
            key: Key('assigned_job_card_${job.bookingId}'),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        '${job.category.label} • ${job.pincodeCluster.code}',
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      Chip(
                        visualDensity: VisualDensity.compact,
                        label: Text(
                          job.status,
                          style: const TextStyle(fontSize: 12),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    job.summary,
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Address: ${job.addressText}',
                    style: theme.textTheme.bodyMedium,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Customer: ${job.customerName ?? 'Customer'} (${job.customerPhone})',
                    style: theme.textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  if (job.estimatedMinInr != null &&
                      job.estimatedMaxInr != null) ...[
                    const SizedBox(height: 6),
                    Text(
                      'Est: ₹${job.estimatedMinInr} – ₹${job.estimatedMaxInr}',
                      style: TextStyle(
                        color: theme.colorScheme.primary,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                  if (job.paymentConfirmed) ...[
                    const SizedBox(height: 6),
                    Text(
                      'Payment Confirmed${job.finalAmountInr != null ? ' • ₹${job.finalAmountInr}' : ''}',
                      style: const TextStyle(
                        color: Color(0xFF065F46),
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                  if (job.customerRating != null) ...[
                    const SizedBox(height: 4),
                    Text(
                      'Customer Rating: ${'★' * job.customerRating!} (${job.customerRating}/5)',
                      style: const TextStyle(
                        color: Color(0xFFB45309),
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                  if (isActive) ...[
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            key: Key('pro_call_button_${job.bookingId}'),
                            onPressed: () =>
                                ContactLauncher.callPhone(job.customerPhone),
                            icon: const Icon(Icons.call_outlined, size: 18),
                            label: const Text('Call'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: OutlinedButton.icon(
                            key: Key('pro_whatsapp_button_${job.bookingId}'),
                            onPressed: () => ContactLauncher.openWhatsApp(
                              job.customerPhone,
                              prefillText:
                                  'Hi, I am your LocalX ${job.category.label} for booking in ${job.pincodeCluster.code}.',
                            ),
                            icon: const Icon(Icons.chat_outlined, size: 18),
                            label: const Text('WhatsApp'),
                          ),
                        ),
                      ],
                    ),
                  ],
                  const SizedBox(height: 10),
                  if (job.status == 'ACCEPTED') ...[
                    FilledButton(
                      key: Key('mark_arrived_button_${job.bookingId}'),
                      onPressed: isUpdating
                          ? null
                          : () => vm.advanceJobStatus(job.bookingId, 'ARRIVED'),
                      child: const Text('Mark Arrived'),
                    ),
                    const SizedBox(height: 6),
                    TextButton(
                      onPressed: isUpdating
                          ? null
                          : () => vm.advanceJobStatus(
                                job.bookingId,
                                'CANCELLED',
                                note: 'Cancelled by professional',
                              ),
                      child: const Text('Cancel Job'),
                    ),
                  ] else if (job.status == 'ARRIVED') ...[
                    FilledButton(
                      key: Key('start_work_button_${job.bookingId}'),
                      onPressed: isUpdating
                          ? null
                          : () =>
                              vm.advanceJobStatus(job.bookingId, 'IN_PROGRESS'),
                      child: const Text('Start Work'),
                    ),
                  ] else if (job.status == 'IN_PROGRESS') ...[
                    FilledButton(
                      key: Key('complete_job_button_${job.bookingId}'),
                      onPressed: isUpdating
                          ? null
                          : () async {
                              final amount =
                                  await _promptFinalAmount(context, job);
                              if (amount != null) {
                                await vm.advanceJobStatus(
                                  job.bookingId,
                                  'COMPLETED',
                                  finalAmountInr: amount,
                                  paymentConfirmed: true,
                                );
                              }
                            },
                      child: const Text('Confirm Payment & Complete'),
                    ),
                  ] else if (job.status == 'COMPLETED' &&
                      !job.paymentConfirmed) ...[
                    FilledButton(
                      key: Key('confirm_payment_button_${job.bookingId}'),
                      onPressed: isUpdating
                          ? null
                          : () async {
                              final amount =
                                  await _promptFinalAmount(context, job);
                              if (amount != null) {
                                await vm.confirmJobPayment(
                                  job.bookingId,
                                  finalAmountInr: amount,
                                );
                              }
                            },
                      child: const Text('Confirm Payment'),
                    ),
                  ],
                ],
              ),
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _buildProfileSection(
    BuildContext context,
    ProfessionalHomeViewModel vm,
    ThemeData theme,
  ) {
    final profile = vm.profile;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (vm.ntfyTopic != null) ...[
          StatusBanner(
            title: 'Free Push Alerts (WebSocket + ntfy)',
            message:
                'In-app WebSocket alerts are active automatically. For free background lock-screen alerts without Firebase, subscribe to topic "${vm.ntfyTopic}" in the open-source ntfy Android app.',
            tone: BannerTone.info,
          ),
          const SizedBox(height: 14),
        ],
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  profile == null ? 'Register Profile' : 'Professional Profile',
                  style: theme.textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<ServiceCategory>(
                  key: const Key('pro_category_dropdown'),
                  value: vm.category,
                  decoration: const InputDecoration(
                    labelText: 'Service Category',
                  ),
                  items: ServiceCategory.values
                      .map(
                        (c) => DropdownMenuItem(
                          value: c,
                          child: Text(c.label),
                        ),
                      )
                      .toList(),
                  onChanged: vm.isSaving
                      ? null
                      : (val) {
                          if (val != null) vm.setCategory(val);
                        },
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<PincodeCluster>(
                  key: const Key('pro_pincode_dropdown'),
                  value: vm.pincodeCluster,
                  decoration: const InputDecoration(
                    labelText: 'Jamshedpur Pincode Cluster',
                  ),
                  items: PincodeCluster.values
                      .map(
                        (p) => DropdownMenuItem(
                          value: p,
                          child: Text(p.label),
                        ),
                      )
                      .toList(),
                  onChanged: vm.isSaving
                      ? null
                      : (val) {
                          if (val != null) vm.setPincodeCluster(val);
                        },
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const Key('pro_locality_input'),
                  controller: _localityController,
                  enabled: !vm.isSaving,
                  decoration: const InputDecoration(
                    labelText: 'Primary Locality / Area',
                    hintText: 'e.g. Bistupur Main Road / Sakchi',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const Key('pro_experience_input'),
                  controller: _experienceController,
                  keyboardType: TextInputType.number,
                  enabled: !vm.isSaving,
                  decoration: const InputDecoration(
                    labelText: 'Experience (years)',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const Key('pro_bio_input'),
                  controller: _bioController,
                  maxLines: 2,
                  enabled: !vm.isSaving,
                  decoration: const InputDecoration(
                    labelText: 'Skills Summary',
                    hintText: 'e.g. Wiring, MCB box, fan & inverter fitting',
                  ),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  key: const Key('save_pro_profile_button'),
                  onPressed: vm.isSaving
                      ? null
                      : () {
                          final exp =
                              int.tryParse(_experienceController.text.trim()) ??
                                  0;
                          vm.saveProfile(
                            localityName: _localityController.text,
                            experienceYears: exp < 0 ? 0 : exp,
                            bio: _bioController.text,
                          );
                        },
                  child: vm.isSaving
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : Text(
                          profile == null ? 'Submit Profile' : 'Save Changes',
                        ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _ConfirmAmountDialog extends StatefulWidget {
  const _ConfirmAmountDialog({required this.initialAmount});

  final int initialAmount;

  @override
  State<_ConfirmAmountDialog> createState() => _ConfirmAmountDialogState();
}

class _ConfirmAmountDialogState extends State<_ConfirmAmountDialog> {
  late final TextEditingController _controller;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(text: widget.initialAmount.toString());
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Confirm UPI / Cash Payment'),
      content: TextField(
        key: const Key('confirm_amount_input'),
        controller: _controller,
        keyboardType: TextInputType.number,
        decoration: const InputDecoration(
          labelText: 'Final Amount Collected (INR)',
          prefixText: '₹ ',
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(null),
          child: const Text('Cancel'),
        ),
        FilledButton(
          key: const Key('confirm_amount_submit'),
          onPressed: () {
            final parsed =
                int.tryParse(_controller.text.trim()) ?? widget.initialAmount;
            Navigator.of(context).pop(parsed < 0 ? 0 : parsed);
          },
          child: const Text('Confirm'),
        ),
      ],
    );
  }
}
