import 'package:flutter/material.dart';

import '../../../../domain/models/pilot_constants.dart';
import '../../../core/widgets/status_banner.dart';
import '../view_models/create_request_view_model.dart';

class CreateRequestScreen extends StatefulWidget {
  const CreateRequestScreen({super.key, required this.viewModel});

  final CreateRequestViewModel viewModel;

  @override
  State<CreateRequestScreen> createState() => _CreateRequestScreenState();
}

class _CreateRequestScreenState extends State<CreateRequestScreen> {
  final _addressController = TextEditingController();
  final _descriptionController = TextEditingController();

  @override
  void dispose() {
    _addressController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'New Service Request',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
      ),
      body: ListenableBuilder(
        listenable: widget.viewModel,
        builder: (context, _) {
          final vm = widget.viewModel;
          final theme = Theme.of(context);
          final analysis = vm.analysis;
          final isBusy = vm.isAnalyzing || vm.isSubmitting;

          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (vm.errorMessage != null) ...[
                  StatusBanner(
                    message: vm.errorMessage!,
                    tone: BannerTone.error,
                  ),
                  const SizedBox(height: 14),
                ],
                Text(
                  'Jamshedpur Locality',
                  style: theme.textTheme.labelLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 8),
                DropdownButtonFormField<PincodeCluster>(
                  key: const Key('request_pincode_dropdown'),
                  value: vm.pincodeCluster,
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
                  onChanged: isBusy
                      ? null
                      : (val) {
                          if (val != null) vm.setPincodeCluster(val);
                        },
                ),
                const SizedBox(height: 14),
                Text(
                  'Category (optional — AI detects automatically)',
                  style: theme.textTheme.labelLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: [
                    ChoiceChip(
                      label: const Text('Auto-detect'),
                      selected: vm.categoryHint == null,
                      onSelected: isBusy
                          ? null
                          : (selected) {
                              if (selected) vm.setCategoryHint(null);
                            },
                    ),
                    ...ServiceCategory.values.map(
                      (cat) => ChoiceChip(
                        label: Text(cat.label),
                        selected: vm.categoryHint == cat,
                        onSelected: isBusy
                            ? null
                            : (selected) {
                                vm.setCategoryHint(selected ? cat : null);
                              },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                TextField(
                  key: const Key('request_address_input'),
                  controller: _addressController,
                  enabled: !isBusy,
                  decoration: const InputDecoration(
                    labelText: 'House / Flat / Landmark',
                    hintText: 'e.g. Flat 302, Green Park, Bistupur',
                    prefixIcon: Icon(Icons.home_outlined),
                  ),
                ),
                const SizedBox(height: 14),
                TextField(
                  key: const Key('request_description_input'),
                  controller: _descriptionController,
                  enabled: !isBusy,
                  maxLines: 4,
                  onChanged: (_) => vm.invalidateAnalysis(),
                  decoration: const InputDecoration(
                    labelText: 'Describe the problem',
                    hintText:
                        'e.g. Kitchen sink pipe is leaking continuously under the basin.',
                    alignLabelWithHint: true,
                  ),
                ),
                const SizedBox(height: 14),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Issue Photos (${vm.photos.length}/${CreateRequestViewModel.maxPhotos})',
                      style: theme.textTheme.labelLarge?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    TextButton.icon(
                      key: const Key('attach_photos_button'),
                      onPressed: isBusy ||
                              vm.photos.length >= CreateRequestViewModel.maxPhotos
                          ? null
                          : vm.pickPhotos,
                      icon: const Icon(Icons.add_a_photo_outlined, size: 18),
                      label: const Text('Attach Photo'),
                    ),
                  ],
                ),
                if (vm.photos.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  SizedBox(
                    height: 88,
                    child: ListView.separated(
                      scrollDirection: Axis.horizontal,
                      itemCount: vm.photos.length,
                      separatorBuilder: (_, __) => const SizedBox(width: 10),
                      itemBuilder: (context, index) {
                        final photo = vm.photos[index];
                        return Stack(
                          children: [
                            ClipRRect(
                              borderRadius: BorderRadius.circular(12),
                              child: Image.memory(
                                photo.bytes,
                                width: 88,
                                height: 88,
                                fit: BoxFit.cover,
                              ),
                            ),
                            Positioned(
                              top: 4,
                              right: 4,
                              child: InkWell(
                                onTap: isBusy
                                    ? null
                                    : () => vm.removePhotoAt(index),
                                child: const CircleAvatar(
                                  radius: 12,
                                  backgroundColor: Colors.black54,
                                  child: Icon(
                                    Icons.close,
                                    size: 14,
                                    color: Colors.white,
                                  ),
                                ),
                              ),
                            ),
                          ],
                        );
                      },
                    ),
                  ),
                ],
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  key: const Key('analyze_request_button'),
                  style: OutlinedButton.styleFrom(
                    minimumSize: const Size.fromHeight(48),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  onPressed: isBusy
                      ? null
                      : () => vm.analyzeDescription(_descriptionController.text),
                  icon: vm.isAnalyzing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.auto_awesome_outlined),
                  label: Text(
                    vm.isAnalyzing
                        ? 'Analyzing with Groq AI...'
                        : 'Get AI Price Estimate',
                  ),
                ),
                if (analysis != null) ...[
                  const SizedBox(height: 18),
                  if (!analysis.isSupported)
                    StatusBanner(
                      title: 'Category Not Yet Supported',
                      message:
                          '${analysis.summary}\n\n${analysis.clarifyingNote}',
                      tone: BannerTone.warning,
                    )
                  else
                    Card(
                      key: const Key('ai_estimate_card'),
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Chip(
                                  label: Text(
                                    analysis.category?.label ?? 'Service',
                                    style: const TextStyle(
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ),
                                Text(
                                  analysis.provider == 'groq'
                                      ? 'Groq AI Estimate'
                                      : 'Rate Card Estimate',
                                  style: theme.textTheme.bodySmall?.copyWith(
                                    color: const Color(0xFF6B7280),
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Text(
                              '₹${analysis.estimatedMinInr} – ₹${analysis.estimatedMaxInr}',
                              key: const Key('ai_price_range_text'),
                              style: theme.textTheme.headlineSmall?.copyWith(
                                fontWeight: FontWeight.w800,
                                color: theme.colorScheme.primary,
                              ),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              analysis.summary,
                              style: theme.textTheme.bodyMedium?.copyWith(
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            if (analysis.matchedTasks.isNotEmpty) ...[
                              const SizedBox(height: 8),
                              Wrap(
                                spacing: 6,
                                runSpacing: 6,
                                children: analysis.matchedTasks
                                    .map(
                                      (task) => Chip(
                                        visualDensity: VisualDensity.compact,
                                        label: Text(
                                          task,
                                          style: const TextStyle(fontSize: 12),
                                        ),
                                      ),
                                    )
                                    .toList(),
                              ),
                            ],
                            const SizedBox(height: 8),
                            Text(
                              analysis.clarifyingNote,
                              style: theme.textTheme.bodySmall?.copyWith(
                                color: const Color(0xFF4B5563),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  key: const Key('submit_request_button'),
                  onPressed: isBusy ||
                          analysis == null ||
                          !analysis.isSupported
                      ? null
                      : () async {
                          final created = await vm.submitRequest(
                            addressText: _addressController.text,
                            description: _descriptionController.text,
                          );
                          if (created != null && context.mounted) {
                            Navigator.of(context).pop(created);
                          }
                        },
                  child: vm.isSubmitting
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text('Submit Request'),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
