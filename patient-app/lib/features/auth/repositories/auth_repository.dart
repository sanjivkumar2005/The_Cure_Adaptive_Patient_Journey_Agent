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
        'full_name': name,
        'email': email,
        'password': password,
        'role': 'patient',
      },
    );
    // Save the profile details the register endpoint does not accept.
    await _client.put<dynamic>(
      '/api/patients/me',
      data: {
        'full_name': name,
        'date_of_birth': dob,
        'phone': phone,
        'gender': gender,
      },
    );
  }

  Future<UserOut> getMe() async {
    final response = await _client.get<Map<String, dynamic>>('/api/auth/me');
    final authData = response.data as Map<String, dynamic>;

    // The auth endpoint only returns id/email/role — enrich with the
    // patient profile when the user is a patient.
    Map<String, dynamic> merged = Map<String, dynamic>.from(authData);
    if (merged['role'] == 'patient') {
      try {
        final profile = await _client
            .get<Map<String, dynamic>>('/api/patients/me');
        final profileData = profile.data as Map<String, dynamic>;
        merged['name'] = profileData['full_name'];
        merged['phone'] = profileData['phone'];
        merged['date_of_birth'] = profileData['date_of_birth'];
        merged['gender'] = profileData['gender'];
        merged['blood_type'] = profileData['blood_type'];
        merged['allergies'] = profileData['allergies'];
      } catch (_) {
        // Profile fetch is best-effort; fall back to auth-only data.
      }
    }
    return UserOut.fromJson(merged);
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
      '/api/patients/me',
      data: {'full_name': name, 'phone': phone, 'allergies': allergies},
    );
  }
}
