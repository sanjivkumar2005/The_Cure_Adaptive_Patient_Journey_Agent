class UserOut {
  final String id;
  final String? patientNumber;
  final String name;
  final String email;
  final String? phone;
  final String? dateOfBirth;
  final String? gender;
  final String? bloodType;
  final String? address;
  final String? emergencyContactName;
  final String? emergencyContactPhone;
  final String? medicalHistory;
  final List<String> allergies;
  final String preferredLanguage;
  final String? avatarUrl;
  final String role;

  UserOut({
    required this.id,
    this.patientNumber,
    required this.name,
    required this.email,
    this.phone,
    this.dateOfBirth,
    this.gender,
    this.bloodType,
    this.address,
    this.emergencyContactName,
    this.emergencyContactPhone,
    this.medicalHistory,
    this.allergies = const [],
    this.preferredLanguage = 'en',
    this.avatarUrl,
    required this.role,
  });

  factory UserOut.fromJson(Map<String, dynamic> json) {
    return UserOut(
      id: json['id']?.toString() ?? '',
      patientNumber: json['patient_number']?.toString(),
      name: json['name']?.toString() ?? json['full_name']?.toString() ?? '',
      email: json['email']?.toString() ?? '',
      phone: json['phone']?.toString(),
      dateOfBirth: json['date_of_birth']?.toString(),
      gender: json['gender']?.toString(),
      bloodType: json['blood_type']?.toString(),
      address: json['address']?.toString(),
      emergencyContactName: json['emergency_contact_name']?.toString(),
      emergencyContactPhone: json['emergency_contact_phone']?.toString(),
      medicalHistory: json['medical_history']?.toString(),
      allergies:
          (json['allergies'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      preferredLanguage: json['preferred_language']?.toString() ?? 'en',
      avatarUrl: json['avatar_url']?.toString(),
      role: json['role']?.toString() ?? 'patient',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'patient_number': patientNumber,
      'name': name,
      'email': email,
      'phone': phone,
      'date_of_birth': dateOfBirth,
      'gender': gender,
      'blood_type': bloodType,
      'address': address,
      'emergency_contact_name': emergencyContactName,
      'emergency_contact_phone': emergencyContactPhone,
      'medical_history': medicalHistory,
      'allergies': allergies,
      'preferred_language': preferredLanguage,
      'avatar_url': avatarUrl,
      'role': role,
    };
  }
}
