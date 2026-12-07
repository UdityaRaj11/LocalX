import 'package:flutter/material.dart';

import '../../../../data/repositories/booking_repository.dart';
import '../../../../domain/models/job_booking.dart';
import '../../../../domain/models/service_request.dart';
import '../../../core/widgets/status_banner.dart';

class RateBookingScreen extends StatefulWidget {
  const RateBookingScreen({
    super.key,
    required this.request,
    required this.bookingRepository,
  });

  final SubmittedServiceRequest request;
  final BookingRepository bookingRepository;

  @override
  State<RateBookingScreen> createState() => _RateBookingScreenState();
}

class _RateBookingScreenState extends State<RateBookingScreen> {
  final _feedbackController = TextEditingController();
  int _selectedRating = 5;
  bool _isSubmitting = false;
  String? _errorMessage;

  @override
  void dispose() {
    _feedbackController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() {
      _isSubmitting = true;
      _errorMessage = null;
    });
    try {
      final updated = await widget.bookingRepository.submitRating(
        widget.request.bookingId,
        rating: _selectedRating,
        feedback: _feedbackController.text,
      );
      if (mounted) {
        Navigator.of(context).pop<AssignedJobBooking>(updated);
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _errorMessage = e.toString();
          _isSubmitting = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'Rate Your Service',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${widget.request.category.label} • ${widget.request.pincodeCluster.code}',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      widget.request.aiSummary ?? widget.request.description,
                      style: theme.textTheme.bodyMedium,
                    ),
                    if (widget.request.professionalName != null) ...[
                      const SizedBox(height: 6),
                      Text(
                        'Professional: ${widget.request.professionalName}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: const Color(0xFF4B5563),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 20),
            if (_errorMessage != null) ...[
              StatusBanner(message: _errorMessage!, tone: BannerTone.error),
              const SizedBox(height: 14),
            ],
            Text(
              'How was your experience? ($_selectedRating / 5)',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(5, (index) {
                final star = index + 1;
                final active = star <= _selectedRating;
                return IconButton(
                  key: Key('star_button_$star'),
                  iconSize: 40,
                  onPressed: _isSubmitting
                      ? null
                      : () => setState(() => _selectedRating = star),
                  icon: Icon(
                    active ? Icons.star_rounded : Icons.star_outline_rounded,
                    color: active
                        ? const Color(0xFFF59E0B)
                        : const Color(0xFF9CA3AF),
                  ),
                );
              }),
            ),
            const SizedBox(height: 16),
            TextField(
              key: const Key('rating_feedback_input'),
              controller: _feedbackController,
              maxLines: 3,
              enabled: !_isSubmitting,
              decoration: const InputDecoration(
                labelText: 'Short Feedback (optional)',
                hintText: 'Punctuality, repair quality, behaviour...',
                alignLabelWithHint: true,
              ),
            ),
            const SizedBox(height: 20),
            FilledButton(
              key: const Key('submit_rating_button'),
              onPressed: _isSubmitting ? null : _submit,
              child: _isSubmitting
                  ? const SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Text('Submit Rating'),
            ),
          ],
        ),
      ),
    );
  }
}
