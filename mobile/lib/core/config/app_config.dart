class AppConfig {
  const AppConfig._();

  /// Override via `--dart-define=API_BASE_URL=http://<LAN_IP>:8000/api/v1`
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1',
  );
}
