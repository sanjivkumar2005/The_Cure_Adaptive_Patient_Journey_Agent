import 'package:dio/dio.dart';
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
      data: {'email': email.trim(), 'password': password},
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
    String preferredLanguage = 'en',
  }) async {
    final normalizedGender = gender.trim().toLowerCase();
    final response = await _client.post<Map<String, dynamic>>(
      '/api/auth/register',
      data: {
        'full_name': name.trim(),
        'email': email.trim(),
        'password': password,
        'date_of_birth': dob,
        'phone': phone.trim(),
        'gender': normalizedGender,
        'preferred_language': preferredLanguage,
        'role': 'patient',
      },
    );
    final data = response.data;
    if (data != null && data['access_token'] != null) {
      await _storage.write(
        key: 'auth_token',
        value: data['access_token'].toString(),
      );
    }
  }

  Future<String> forgotPassword(String email, {String? newPassword}) async {
    final response = await _client.post<Map<String, dynamic>>(
      '/api/auth/forgot-password',
      data: {
        'email': email.trim(),
        if (newPassword != null && newPassword.isNotEmpty)
          'new_password': newPassword,
      },
    );
    return response.data?['message']?.toString() ?? 'Password updated.';
  }

  Future<UserOut> getMe() async {
    final response = await _client.get<Map<String, dynamic>>('/api/auth/me');
    final authData = response.data as Map<String, dynamic>;

    Map<String, dynamic> merged = Map<String, dynamic>.from(authData);
    if (merged['role'] == 'patient') {
      try {
        final profile = await _client
            .get<Map<String, dynamic>>('/api/patients/me');
        final profileData = profile.data as Map<String, dynamic>;
        merged['name'] = profileData['full_name'] ?? merged['full_name'];
        merged['patient_number'] = profileData['patient_number'];
        merged['phone'] = profileData['phone'];
        merged['date_of_birth'] = profileData['date_of_birth'];
        merged['gender'] = profileData['gender'];
        merged['blood_type'] = profileData['blood_type'];
        merged['address'] = profileData['address'];
        merged['emergency_contact_name'] =
            profileData['emergency_contact_name'];
        merged['emergency_contact_phone'] =
            profileData['emergency_contact_phone'];
        merged['medical_history'] = profileData['medical_history'];
        merged['allergies'] = profileData['allergies'];
        merged['preferred_language'] = profileData['preferred_language'];
        merged['avatar_url'] = profileData['avatar_url'];
      } catch (_) {}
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
    String? dateOfBirth,
    String? gender,
    String? bloodType,
    String? address,
    String? emergencyContactName,
    String? emergencyContactPhone,
    String? medicalHistory,
    List<String>? allergies,
    String? preferredLanguage,
  }) async {
    await _client.put<dynamic>(
      '/api/patients/me',
      data: {
        'full_name': name,
        if (phone != null) 'phone': phone,
        if (dateOfBirth != null && dateOfBirth.isNotEmpty)
          'date_of_birth': dateOfBirth,
        if (gender != null && gender.isNotEmpty) 'gender': gender.toLowerCase(),
        if (bloodType != null) 'blood_type': bloodType,
        if (address != null) 'address': address,
        if (emergencyContactName != null)
          'emergency_contact_name': emergencyContactName,
        if (emergencyContactPhone != null)
          'emergency_contact_phone': emergencyContactPhone,
        if (medicalHistory != null) 'medical_history': medicalHistory,
        if (allergies != null) 'allergies': allergies,
        if (preferredLanguage != null) 'preferred_language': preferredLanguage,
      },
    );
  }

  Future<void> uploadAvatar(String filePath) async {
    final formData = FormData.fromMap({
      'file': await MultipartFile.fromFile(filePath),
    });
    await _client.postMultipart<dynamic>(
      '/api/patients/me/avatar',
      formData: formData,
    );
  }
}
