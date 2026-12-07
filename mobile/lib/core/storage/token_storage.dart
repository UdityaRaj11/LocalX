import 'package:shared_preferences/shared_preferences.dart';

abstract class TokenStorage {
  Future<String?> readToken();
  Future<void> writeToken(String token);
  Future<void> clearToken();
}

class PrefsTokenStorage implements TokenStorage {
  PrefsTokenStorage(this._prefs);

  final SharedPreferences _prefs;
  static const String _tokenKey = 'localx_auth_token';

  @override
  Future<String?> readToken() async => _prefs.getString(_tokenKey);

  @override
  Future<void> writeToken(String token) async {
    await _prefs.setString(_tokenKey, token);
  }

  @override
  Future<void> clearToken() async {
    await _prefs.remove(_tokenKey);
  }
}

class InMemoryTokenStorage implements TokenStorage {
  String? _token;

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<void> writeToken(String token) async {
    _token = token;
  }

  @override
  Future<void> clearToken() async {
    _token = null;
  }
}
