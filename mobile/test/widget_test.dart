import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:localx_app/app.dart';
import 'package:localx_app/core/network/api_client.dart';
import 'package:localx_app/core/storage/token_storage.dart';
import 'package:localx_app/data/repositories/auth_repository.dart';
import 'package:localx_app/data/repositories/booking_repository.dart';
import 'package:localx_app/data/repositories/professional_repository.dart';
import 'package:localx_app/data/repositories/request_repository.dart';
import 'package:localx_app/data/services/auth_service.dart';
import 'package:localx_app/data/services/booking_service.dart';
import 'package:localx_app/data/services/professional_service.dart';
import 'package:localx_app/data/services/request_service.dart';
import 'package:localx_app/domain/models/pilot_constants.dart';
import 'package:localx_app/ui/features/auth/view_models/auth_view_model.dart';
import 'package:localx_app/ui/features/customer/view_models/create_request_view_model.dart';
import 'package:localx_app/ui/features/customer/view_models/customer_home_view_model.dart';
import 'package:localx_app/ui/features/customer/views/create_request_screen.dart';
import 'package:localx_app/ui/features/customer/views/customer_home_screen.dart';
import 'package:localx_app/ui/features/professional/view_models/professional_home_view_model.dart';
import 'package:localx_app/ui/features/professional/views/professional_home_screen.dart';

void main() {
  testWidgets(
      'Phone OTP login, customer AI request submission, and professional mode switch',
      (WidgetTester tester) async {
    var currentRole = 'customer';
    const hasProfile = false;
    final submittedRequests = <Map<String, dynamic>>[];

    final mockHttpClient = MockClient((request) async {
      final path = request.url.path;

      if (path.endsWith('/auth/otp/request')) {
        return http.Response(
          jsonEncode({
            'phone': '+919876543210',
            'expires_in_seconds': 300,
            'message': 'OTP sent',
            'dev_otp': '123456',
          }),
          200,
        );
      }

      if (path.endsWith('/auth/otp/verify')) {
        return http.Response(
          jsonEncode({
            'access_token': 'test-jwt-token',
            'token_type': 'bearer',
            'expires_in_seconds': 3600,
            'user': {
              'id': 'user-1',
              'phone': '+919876543210',
              'full_name': 'Amit Verma',
              'role': currentRole,
              'default_pincode': '831001',
              'has_professional_profile': hasProfile,
              'is_active': true,
            },
          }),
          200,
        );
      }

      if (path.endsWith('/auth/me') && request.method == 'PATCH') {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        if (body['role'] != null) {
          currentRole = body['role'] as String;
        }
        return http.Response(
          jsonEncode({
            'id': 'user-1',
            'phone': '+919876543210',
            'full_name': 'Amit Verma',
            'role': currentRole,
            'default_pincode': '831001',
            'has_professional_profile': hasProfile,
            'is_active': true,
          }),
          200,
        );
      }

      if (path.endsWith('/requests/my') && request.method == 'GET') {
        return http.Response(
          jsonEncode({
            'items': submittedRequests,
            'total': submittedRequests.length,
          }),
          200,
        );
      }

      if (path.endsWith('/requests/analyze') && request.method == 'POST') {
        return http.Response(
          jsonEncode({
            'category': 'plumber',
            'is_supported': true,
            'summary': 'Kitchen sink pipe leaking under basin.',
            'estimated_min_inr': 249,
            'estimated_max_inr': 549,
            'requires_inspection': true,
            'matched_tasks': ['Sink / Washbasin / Exposed Pipe Leak Repair'],
            'clarifying_note': 'Final quote after on-site inspection.',
            'provider': 'groq',
          }),
          200,
        );
      }

      if (path.endsWith('/requests') && request.method == 'POST') {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        final created = {
          'request_id': 'req-1',
          'booking_id': 'book-1',
          'customer_id': 'user-1',
          'category': body['category'],
          'pincode_cluster': body['pincode_cluster'],
          'address_text': body['address_text'],
          'description': body['description'],
          'ai_summary': body['ai_summary'],
          'estimated_min_inr': body['estimated_min_inr'],
          'estimated_max_inr': body['estimated_max_inr'],
          'image_urls': body['image_urls'],
          'status': 'BROADCASTING',
          'matched_professionals_count': 2,
          'created_at': '2026-12-04T15:00:00Z',
        };
        submittedRequests.add(created);
        return http.Response(jsonEncode(created), 201);
      }

      if (path.endsWith('/professionals/me') && request.method == 'GET') {
        return http.Response(jsonEncode({'detail': 'Not found'}), 404);
      }

      return http.Response(jsonEncode({'detail': 'Unhandled route: $path'}), 404);
    });

    final apiClient = ApiClient(
      baseUrl: 'http://localhost:8000/api/v1',
      httpClient: mockHttpClient,
    );
    final authRepository = AuthRepository(
      authService: AuthService(apiClient: apiClient),
      apiClient: apiClient,
      tokenStorage: InMemoryTokenStorage(),
    );
    final professionalRepository = ProfessionalRepository(
      service: ProfessionalService(apiClient: apiClient),
    );
    final requestRepository = RequestRepository(
      service: RequestService(apiClient: apiClient),
    );
    final bookingRepository = BookingRepository(
      service: BookingService(apiClient: apiClient),
    );
    final authViewModel = AuthViewModel(authRepository: authRepository);
    await authViewModel.initialize();

    await tester.pumpWidget(
      LocalXApp(
        authViewModel: authViewModel,
        professionalRepository: professionalRepository,
        requestRepository: requestRepository,
        bookingRepository: bookingRepository,
      ),
    );
    await tester.pumpAndSettle();

    // 1. Login with OTP
    await tester.enterText(find.byKey(const Key('phone_input')), '9876543210');
    await tester.tap(find.byKey(const Key('request_otp_button')));
    await tester.pumpAndSettle();

    await tester.enterText(find.byKey(const Key('otp_input')), '123456');
    await tester.tap(find.byKey(const Key('verify_otp_button')));
    await tester.pumpAndSettle();

    expect(find.text('Service Locality'), findsOneWidget);

    // 2. Open AI Request Intake flow
    await tester.tap(find.byKey(const Key('new_ai_request_button')));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.byKey(const Key('request_address_input')),
      'Flat 302, Green Park, Bistupur',
    );
    await tester.enterText(
      find.byKey(const Key('request_description_input')),
      'Water leaking under kitchen sink pipe',
    );

    await tester.ensureVisible(find.byKey(const Key('analyze_request_button')));
    await tester.tap(find.byKey(const Key('analyze_request_button')));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('ai_estimate_card')), findsOneWidget);
    expect(find.text('₹249 – ₹549'), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('submit_request_button')));
    await tester.tap(find.byKey(const Key('submit_request_button')));
    await tester.pumpAndSettle();

    expect(find.text('BROADCASTING'), findsOneWidget);
    expect(find.text('Est: ₹249 – ₹549'), findsOneWidget);

    // 3. Switch to Professional Mode
    await tester.tap(find.byKey(const Key('switch_role_button')));
    await tester.pumpAndSettle();

    expect(find.text('Complete Your Professional Onboarding'), findsOneWidget);
  });

  testWidgets('CreateRequestScreen attaches up to 3 photos and uploads on submit',
      (WidgetTester tester) async {
    var uploadCount = 0;

    final mockHttpClient = MockClient((request) async {
      final path = request.url.path;
      if (path.endsWith('/requests/analyze')) {
        return http.Response(
          jsonEncode({
            'category': 'electrician',
            'is_supported': true,
            'summary': 'Burnt wall socket replacement.',
            'estimated_min_inr': 149,
            'estimated_max_inr': 299,
            'requires_inspection': true,
            'matched_tasks': ['Switch / Socket Replacement or Repair'],
            'clarifying_note': 'Parts extra at MRP.',
            'provider': 'groq',
          }),
          200,
        );
      }
      if (path.endsWith('/uploads/request-images')) {
        uploadCount += 1;
        return http.Response(
          jsonEncode({
            'images': [
              {
                'url': '/uploads/requests/u1/sock.jpg',
                'filename': 'sock.jpg',
                'size_bytes': 8,
                'content_type': 'image/jpeg',
              }
            ],
          }),
          201,
        );
      }
      if (path.endsWith('/requests')) {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        return http.Response(
          jsonEncode({
            'request_id': 'req-2',
            'booking_id': 'book-2',
            'customer_id': 'user-1',
            'category': body['category'],
            'pincode_cluster': body['pincode_cluster'],
            'address_text': body['address_text'],
            'description': body['description'],
            'ai_summary': body['ai_summary'],
            'estimated_min_inr': body['estimated_min_inr'],
            'estimated_max_inr': body['estimated_max_inr'],
            'image_urls': body['image_urls'],
            'status': 'BROADCASTING',
            'matched_professionals_count': 1,
            'created_at': '2026-12-04T15:05:00Z',
          }),
          201,
        );
      }
      return http.Response('{}', 404);
    });

    final apiClient = ApiClient(
      baseUrl: 'http://localhost:8000/api/v1',
      httpClient: mockHttpClient,
    );
    final repo = RequestRepository(service: RequestService(apiClient: apiClient));

    final validPng = Uint8List.fromList([
      0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,
      0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
      0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
      0x08, 0x06, 0x00, 0x00, 0x00, 0x1F, 0x15, 0xC4,
      0x89, 0x00, 0x00, 0x00, 0x0A, 0x49, 0x44, 0x41,
      0x54, 0x78, 0x9C, 0x63, 0x00, 0x01, 0x00, 0x00,
      0x05, 0x00, 0x01, 0x0D, 0x0A, 0x2D, 0xB4, 0x00,
      0x00, 0x00, 0x00, 0x49, 0x45, 0x4E, 0x44, 0xAE,
      0x42, 0x60, 0x82,
    ]);

    final vm = CreateRequestViewModel(
      requestRepository: repo,
      initialPincode: PincodeCluster.bistupurSakchi,
      customImagePicker: (_) async => [
        AttachedPhoto(
          filename: 'socket.png',
          bytes: validPng,
          mimeType: 'image/png',
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: CreateRequestScreen(viewModel: vm),
      ),
    );

    await tester.enterText(
      find.byKey(const Key('request_address_input')),
      'Bistupur Main Road',
    );
    await tester.enterText(
      find.byKey(const Key('request_description_input')),
      'Power socket sparked and melted',
    );

    await tester.tap(find.byKey(const Key('attach_photos_button')));
    await tester.pumpAndSettle();
    expect(find.text('Issue Photos (1/3)'), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('analyze_request_button')));
    await tester.tap(find.byKey(const Key('analyze_request_button')));
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.byKey(const Key('submit_request_button')));
    await tester.tap(find.byKey(const Key('submit_request_button')));
    await tester.pumpAndSettle();

    expect(uploadCount, 1);
  });

  testWidgets('Professional Job Feed single-tap Accept Job and 409 conflict handling',
      (WidgetTester tester) async {
    var acceptCount = 0;

    final mockHttpClient = MockClient((request) async {
      final path = request.url.path;

      if (path.endsWith('/professionals/me')) {
        return http.Response(
          jsonEncode({
            'id': 'prof-1',
            'user_id': 'user-pro',
            'phone': '+919876501001',
            'full_name': 'Ramesh Electrician',
            'category': 'electrician',
            'pincode_cluster': '831001',
            'locality_name': 'Bistupur',
            'experience_years': 6,
            'bio': 'Wiring & MCB',
            'is_verified': true,
            'is_available': true,
            'rating_avg': 4.8,
            'completed_jobs_count': 12,
          }),
          200,
        );
      }

      if (path.endsWith('/bookings/feed')) {
        final items = acceptCount == 0
            ? [
                {
                  'booking_id': 'book-101',
                  'request_id': 'req-101',
                  'category': 'electrician',
                  'pincode_cluster': '831001',
                  'locality_label': 'Bistupur & Sakchi (831001)',
                  'summary': 'Main MCB tripping repeatedly',
                  'estimated_min_inr': 249,
                  'estimated_max_inr': 499,
                  'image_urls': <String>[],
                  'status': 'BROADCASTING',
                  'created_at': '2026-12-04T15:30:00Z',
                }
              ]
            : <Map<String, dynamic>>[];
        return http.Response(
          jsonEncode({
            'eligible': true,
            'items': items,
            'total': items.length,
          }),
          200,
        );
      }

      if (path.endsWith('/bookings/my-jobs')) {
        return http.Response(
          jsonEncode({'items': <Map<String, dynamic>>[], 'total': 0}),
          200,
        );
      }

      if (path.endsWith('/notifications/my')) {
        return http.Response(
          jsonEncode({
            'items': <Map<String, dynamic>>[],
            'unread_count': 0,
            'ntfy_topic': 'localx-pro-prof-1',
          }),
          200,
        );
      }

      if (path.endsWith('/bookings/book-101/accept')) {
        acceptCount += 1;
        if (acceptCount == 1) {
          return http.Response(
            jsonEncode({
              'message': 'Job accepted!',
              'booking': {
                'booking_id': 'book-101',
                'request_id': 'req-101',
                'category': 'electrician',
                'pincode_cluster': '831001',
                'locality_label': 'Bistupur & Sakchi (831001)',
                'summary': 'Main MCB tripping repeatedly',
                'description': 'Main MCB tripping repeatedly',
                'address_text': 'Flat 4A, Bistupur Enclave',
                'customer_name': 'Ritu',
                'customer_phone': '+919876502000',
                'estimated_min_inr': 249,
                'estimated_max_inr': 499,
                'image_urls': <String>[],
                'status': 'ACCEPTED',
                'accepted_at': '2026-12-04T15:31:00Z',
                'created_at': '2026-12-04T15:30:00Z',
              },
            }),
            200,
          );
        }
        return http.Response(
          jsonEncode({'detail': 'Already accepted'}),
          409,
        );
      }

      if (path.endsWith('/bookings/book-101/status')) {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        final nextStatus = body['status'] as String;
        return http.Response(
          jsonEncode({
            'booking_id': 'book-101',
            'request_id': 'req-101',
            'category': 'electrician',
            'pincode_cluster': '831001',
            'locality_label': 'Bistupur & Sakchi (831001)',
            'summary': 'Main MCB tripping repeatedly',
            'description': 'Main MCB tripping repeatedly',
            'address_text': 'Flat 4A, Bistupur Enclave',
            'customer_name': 'Ritu',
            'customer_phone': '+919876502000',
            'estimated_min_inr': 249,
            'estimated_max_inr': 499,
            'final_amount_inr': body['final_amount_inr'],
            'payment_confirmed': body['payment_confirmed'] ?? false,
            'image_urls': <String>[],
            'status': nextStatus,
            'accepted_at': '2026-12-04T15:31:00Z',
            'completed_at':
                nextStatus == 'COMPLETED' ? '2026-12-07T10:30:00Z' : null,
            'created_at': '2026-12-04T15:30:00Z',
          }),
          200,
        );
      }

      return http.Response('{}', 404);
    });

    final apiClient = ApiClient(
      baseUrl: 'http://localhost:8000/api/v1',
      httpClient: mockHttpClient,
    );
    final proVm = ProfessionalHomeViewModel(
      repository: ProfessionalRepository(
        service: ProfessionalService(apiClient: apiClient),
      ),
      bookingRepository: BookingRepository(
        service: BookingService(apiClient: apiClient),
      ),
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ProfessionalHomeScreen(viewModel: proVm),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Main MCB tripping repeatedly'), findsOneWidget);
    expect(find.byKey(const Key('accept_job_button_book-101')), findsOneWidget);

    await tester.tap(find.byKey(const Key('accept_job_button_book-101')));
    await tester.pumpAndSettle();

    // Moves to My Jobs and unlocks customer address, phone, Call & WhatsApp buttons
    expect(find.text('Address: Flat 4A, Bistupur Enclave'), findsOneWidget);
    expect(find.text('Customer: Ritu (+919876502000)'), findsOneWidget);
    expect(find.byKey(const Key('pro_call_button_book-101')), findsOneWidget);
    expect(find.byKey(const Key('pro_whatsapp_button_book-101')), findsOneWidget);

    // Day 4 lifecycle: Mark Arrived -> Start Work -> Confirm Payment & Complete
    await tester.ensureVisible(find.byKey(const Key('mark_arrived_button_book-101')));
    await tester.tap(find.byKey(const Key('mark_arrived_button_book-101')));
    await tester.pumpAndSettle();
    expect(find.text('ARRIVED'), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('start_work_button_book-101')));
    await tester.tap(find.byKey(const Key('start_work_button_book-101')));
    await tester.pumpAndSettle();
    expect(find.text('IN_PROGRESS'), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('complete_job_button_book-101')));
    await tester.tap(find.byKey(const Key('complete_job_button_book-101')));
    await tester.pumpAndSettle();

    await tester.enterText(find.byKey(const Key('confirm_amount_input')), '350');
    await tester.tap(find.byKey(const Key('confirm_amount_submit')));
    await tester.pumpAndSettle();

    expect(find.text('COMPLETED'), findsOneWidget);
    expect(find.text('Payment Confirmed • ₹350'), findsOneWidget);

    // Second accept attempt triggers 409 conflict handling cleanly
    final secondOk = await proVm.acceptJob('book-101');
    await tester.pumpAndSettle();
    expect(secondOk, isFalse);
    expect(
      find.text('Job was already accepted by another professional.'),
      findsOneWidget,
    );
  });

  testWidgets('Customer post-completion 1-to-5 star rating flow',
      (WidgetTester tester) async {
    final mockHttpClient = MockClient((request) async {
      final path = request.url.path;

      if (path.endsWith('/requests/my')) {
        return http.Response(
          jsonEncode({
            'items': [
              {
                'request_id': 'req-55',
                'booking_id': 'book-55',
                'customer_id': 'user-1',
                'category': 'plumber',
                'pincode_cluster': '831005',
                'address_text': 'Kadma Block B',
                'description': 'Tap washer fixed',
                'ai_summary': 'Bathroom tap repair',
                'estimated_min_inr': 149,
                'estimated_max_inr': 349,
                'image_urls': <String>[],
                'status': 'COMPLETED',
                'professional_id': 'prof-2',
                'professional_name': 'Arjun Plumber',
                'professional_phone': '+919876513001',
                'final_amount_inr': 200,
                'payment_confirmed': true,
                'customer_rating': null,
                'customer_feedback': null,
                'created_at': '2026-12-07T09:00:00Z',
              }
            ],
            'total': 1,
          }),
          200,
        );
      }

      if (path.endsWith('/bookings/book-55/rating')) {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        return http.Response(
          jsonEncode({
            'booking_id': 'book-55',
            'request_id': 'req-55',
            'category': 'plumber',
            'pincode_cluster': '831005',
            'locality_label': 'Kadma & Sonari (831005)',
            'summary': 'Bathroom tap repair',
            'description': 'Tap washer fixed',
            'address_text': 'Kadma Block B',
            'customer_name': 'Meena',
            'customer_phone': '+919876513000',
            'professional_id': 'prof-2',
            'professional_name': 'Arjun Plumber',
            'professional_phone': '+919876513001',
            'estimated_min_inr': 149,
            'estimated_max_inr': 349,
            'final_amount_inr': 200,
            'payment_confirmed': true,
            'customer_rating': body['rating'],
            'customer_feedback': body['feedback'],
            'image_urls': <String>[],
            'status': 'COMPLETED',
            'accepted_at': '2026-12-07T09:05:00Z',
            'completed_at': '2026-12-07T09:45:00Z',
            'created_at': '2026-12-07T09:00:00Z',
          }),
          200,
        );
      }

      return http.Response('{}', 404);
    });

    final apiClient = ApiClient(
      baseUrl: 'http://localhost:8000/api/v1',
      httpClient: mockHttpClient,
    );
    final authRepository = AuthRepository(
      authService: AuthService(apiClient: apiClient),
      apiClient: apiClient,
      tokenStorage: InMemoryTokenStorage(),
    );
    final authVm = AuthViewModel(authRepository: authRepository);
    await authVm.initialize();

    final requestRepo =
        RequestRepository(service: RequestService(apiClient: apiClient));
    final bookingRepo =
        BookingRepository(service: BookingService(apiClient: apiClient));
    final customerVm = CustomerHomeViewModel(
      authViewModel: authVm,
      requestRepository: requestRepo,
      bookingRepository: bookingRepo,
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: CustomerHomeScreen(
            viewModel: customerVm,
            requestRepository: requestRepo,
            bookingRepository: bookingRepo,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('rate_booking_button_book-55')), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('rate_booking_button_book-55')));
    await tester.tap(find.byKey(const Key('rate_booking_button_book-55')));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('star_button_5')));
    await tester.enterText(
      find.byKey(const Key('rating_feedback_input')),
      'Very neat work!',
    );
    await tester.tap(find.byKey(const Key('submit_rating_button')));
    await tester.pumpAndSettle();

    expect(find.text('Your Rating: ★★★★★ (5/5)'), findsOneWidget);
  });
}
