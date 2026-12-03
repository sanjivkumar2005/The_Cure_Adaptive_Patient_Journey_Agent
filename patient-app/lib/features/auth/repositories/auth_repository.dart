import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../../../core/api/dio_client.dart';
import '../../../core/models/user_model.dart';

class TokenResponse {
  final String accessToken;
  final String tokenType;

  TokenResponse({required this.accessToken, required this.tokenType});

  factory TokenResponse.fromJson(Map<String, dynamic> json) {
    return TokenResponse(
      accessToken: json['access_token']?.toString() ?? '',
      tokenType: json['token_type']?.toString() ?? 'bearer',
    );
  }
}

class AuthRepository {
  final DioClient _client = DioClient.instance;
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  Future<TokenResponse> login(String email, String password) async {
    final response = await _client.post<Map<String, dynamic>>(
      '/api/auth/login',
      data: {'email': email, 'password': password},
    );
    final token = TokenResponse.fromJson(
      response.data as Map<String, dynamic>,
    );
    await _storage.write(key: 'auth_token', value: token.accessToken);
    return token;
  }

  Future<void> register({
    required String name,
    required String email,
    required String password,
    required String dob,
    required String phone,
    required String gender,
  }) async {
    await _client.post<dynamic>(
      '/api/auth/register',
      data: {
        'name': name,
        'email': email,
        'password': password,
        'date_of_birth': dob,
        'phone': phone,
        'gender': gender,
        'role': 'patient',
      },
    );
  }

  Future<UserOut> getMe() async {
    final response = await _client.get<Map<String, dynamic>>('/api/auth/me');
    return UserOut.fromJson(response.data as Map<String, dynamic>);
  }

  Future<void> logout() async {
    await _storage.delete(key: 'auth_token');
  }

  Future<String?> getStoredToken() async {
    return _storage.read(key: 'auth_token');
  }

  Future<void> updateProfile({
    required String name,
    String? phone,
    List<String>? allergies,
  }) async {
    await _client.put<dynamic>(
      '/api/auth/me',
      data: {'name': name, 'phone': phone, 'allergies': allergies},
    );
  }
}
