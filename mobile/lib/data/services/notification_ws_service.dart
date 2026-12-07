import 'dart:async';
import 'dart:convert';
import 'dart:io';

class NotificationEvent {
  const NotificationEvent({
    required this.eventType,
    this.bookingId,
    this.title,
    this.body,
  });

  final String eventType;
  final String? bookingId;
  final String? title;
  final String? body;

  factory NotificationEvent.fromJson(Map<String, dynamic> json) {
    return NotificationEvent(
      eventType: (json['event_type'] as String?) ?? 'UNKNOWN',
      bookingId: json['booking_id']?.toString(),
      title: json['title'] as String?,
      body: json['body'] as String?,
    );
  }
}

class NotificationWsService {
  NotificationWsService({required this.apiBaseUrl});

  final String apiBaseUrl;
  final StreamController<NotificationEvent> _controller =
      StreamController<NotificationEvent>.broadcast();

  Stream<NotificationEvent> get events => _controller.stream;

  WebSocket? _socket;
  Timer? _pingTimer;
  bool _disposed = false;

  Future<void> connect(String token) async {
    if (_disposed || token.isEmpty) {
      return;
    }
    await disconnect();

    final httpUri = Uri.parse(apiBaseUrl);
    final wsScheme = httpUri.scheme == 'https' ? 'wss' : 'ws';
    final wsUri = httpUri.replace(
      scheme: wsScheme,
      path: '${httpUri.path}/ws/notifications',
      queryParameters: {'token': token},
    );

    try {
      _socket = await WebSocket.connect(wsUri.toString());
      _socket!.listen(
        (raw) {
          if (raw is String) {
            try {
              final decoded = jsonDecode(raw) as Map<String, dynamic>;
              final event = NotificationEvent.fromJson(decoded);
              if (event.eventType != 'PONG' && !_controller.isClosed) {
                _controller.add(event);
              }
            } catch (_) {}
          }
        },
        onDone: () => _socket = null,
        onError: (_) => _socket = null,
      );

      _pingTimer = Timer.periodic(const Duration(seconds: 30), (_) {
        try {
          _socket?.add('ping');
        } catch (_) {}
      });
    } catch (_) {
      // Fallback polling / pull-to-refresh remains available if WS cannot connect.
    }
  }

  Future<void> disconnect() async {
    _pingTimer?.cancel();
    _pingTimer = null;
    try {
      await _socket?.close();
    } catch (_) {}
    _socket = null;
  }

  Future<void> dispose() async {
    _disposed = true;
    await disconnect();
    await _controller.close();
  }
}
