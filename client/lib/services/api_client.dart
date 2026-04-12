import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/detection_result.dart';

class ApiClient {
  final String baseUrl;
  String? _token;

  ApiClient({required this.baseUrl});

  void setToken(String token) {
    _token = token;
  }

  bool get isAuthenticated => _token != null;

  Map<String, String> get _headers {
    final headers = <String, String>{
      'Content-Type': 'application/json',
    };
    if (_token != null) {
      headers['Authorization'] = 'Bearer $_token';
    }
    return headers;
  }

  // Timeout mạng LAN — ngắn vì cùng mạng
  static const _timeout = Duration(seconds: 5);

  Future<bool> login(String username, String password) async {
    try {
      final res = await http
          .post(
            Uri.parse('$baseUrl/auth/login'),
            headers: {'Content-Type': 'application/json'},
            body: json.encode({'username': username, 'password': password}),
          )
          .timeout(_timeout);
          
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        _token = data['token'];
        return true;
      }
    } catch (_) {}
    return false;
  }

  Future<bool> checkHealth({bool requireReady = false}) async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/health'), headers: _headers)
          .timeout(_timeout);
      if (res.statusCode != 200) {
        return false;
      }

      final data = json.decode(utf8.decode(res.bodyBytes));
      final status = data['status']?.toString();
      if (status == 'error') {
        return false;
      }
      if (requireReady) {
        return data['ready_for_inference'] == true;
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<Map<String, dynamic>?> getHealthDetails() async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/health'), headers: _headers)
          .timeout(_timeout);
      if (res.statusCode == 200) {
        return json.decode(utf8.decode(res.bodyBytes));
      }
    } catch (_) {}
    return null;
  }

  // --- Users API ---
  Future<List<Map<String, dynamic>>> getUsers() async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/users?token=$_token'), headers: _headers)
          .timeout(_timeout);
      if (res.statusCode == 200) {
        final List<dynamic> list = json.decode(utf8.decode(res.bodyBytes));
        return list.cast<Map<String, dynamic>>();
      }
    } catch (_) {}
    return [];
  }

  Future<bool> createUser(String username, String password, String role) async {
    try {
      final res = await http
          .post(
            Uri.parse('$baseUrl/users?token=$_token'),
            headers: _headers,
            body: json.encode({'username': username, 'password': password, 'role': role}),
          )
          .timeout(_timeout);
      return res.statusCode == 200;
    } catch (_) {}
    return false;
  }

  Future<bool> updateUser(int id, {String? password, String? role}) async {
    try {
      final body = <String, dynamic>{};
      if (password != null && password.isNotEmpty) body['password'] = password;
      if (role != null) body['role'] = role;
      
      final res = await http
          .put(
            Uri.parse('$baseUrl/users/$id?token=$_token'),
            headers: _headers,
            body: json.encode(body),
          )
          .timeout(_timeout);
      return res.statusCode == 200;
    } catch (_) {}
    return false;
  }

  Future<bool> deleteUser(int id) async {
    try {
      final res = await http
          .delete(Uri.parse('$baseUrl/users/$id?token=$_token'), headers: _headers)
          .timeout(_timeout);
      return res.statusCode == 200;
    } catch (_) {}
    return false;
  }

  Future<DetectionResult?> getLatestResult() async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/results/latest'), headers: _headers)
          .timeout(_timeout);
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        return DetectionResult.fromJson(data);
      }
    } catch (_) {}
    return null;
  }

  Future<List<DetectionResult>> getHistory({int limit = 20}) async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/results/history?limit=$limit'), headers: _headers)
          .timeout(_timeout);
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        final results = data['results'] as List? ?? [];
        return results.map((e) => DetectionResult.fromJson(e)).toList();
      }
    } catch (_) {}
    return [];
  }

  Future<DetectionStats> getStats() async {
    try {
      final res = await http
          .get(Uri.parse('$baseUrl/results/stats'), headers: _headers)
          .timeout(_timeout);
      if (res.statusCode == 200) {
        final data = json.decode(utf8.decode(res.bodyBytes));
        return DetectionStats.fromJson(data);
      }
    } catch (_) {}
    return DetectionStats.empty();
  }

  /// Tạo URL đầy đủ cho snapshot image
  String snapshotUrl(String? path) {
    if (path == null || path.isEmpty) return '';
    if (path.startsWith('http')) return path;
    return '$baseUrl$path';
  }
}
