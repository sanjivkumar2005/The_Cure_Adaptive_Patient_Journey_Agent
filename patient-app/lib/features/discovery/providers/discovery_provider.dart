import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class HospitalModel {
  final String id;
  final String name;
  final String? city;
  final String? address;
  final String? phone;
  final String? email;
  final String? description;
  final List<String> departments;
  final List<String> facilities;
  final int activeDoctorsCount;

  HospitalModel({
    required this.id,
    required this.name,
    this.city,
    this.address,
    this.phone,
    this.email,
    this.description,
    this.departments = const [],
    this.facilities = const [],
    this.activeDoctorsCount = 0,
  });

  factory HospitalModel.fromJson(Map<String, dynamic> json) {
    return HospitalModel(
      id: json['id']?.toString() ?? '',
      name: json['name']?.toString() ?? 'Hospital',
      city: json['city']?.toString(),
      address: json['address']?.toString(),
      phone: json['phone']?.toString(),
      email: json['email']?.toString(),
      description: json['description']?.toString(),
      departments:
          (json['departments'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      facilities:
          (json['facilities'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      activeDoctorsCount: (json['active_doctors_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class DoctorModel {
  final String id;
  final String userId;
  final String? hospitalId;
  final String? hospitalName;
  final String? hospitalCity;
  final String fullName;
  final String specialisation;
  final String? qualification;
  final int experienceYears;
  final double? consultationFee;
  final String? bio;
  final bool isAvailable;
  final bool isActive;

  DoctorModel({
    required this.id,
    required this.userId,
    this.hospitalId,
    this.hospitalName,
    this.hospitalCity,
    required this.fullName,
    required this.specialisation,
    this.qualification,
    this.experienceYears = 0,
    this.consultationFee,
    this.bio,
    this.isAvailable = true,
    this.isActive = true,
  });

  factory DoctorModel.fromJson(Map<String, dynamic> json) {
    return DoctorModel(
      id: json['id']?.toString() ?? '',
      userId: json['user_id']?.toString() ?? '',
      hospitalId: json['hospital_id']?.toString(),
      hospitalName: json['hospital_name']?.toString(),
      hospitalCity: json['hospital_city']?.toString(),
      fullName: json['full_name']?.toString() ?? 'Doctor',
      specialisation: json['specialisation']?.toString() ?? 'General Medicine',
      qualification: json['qualification']?.toString(),
      experienceYears: (json['experience_years'] as num?)?.toInt() ?? 0,
      consultationFee: (json['consultation_fee'] as num?)?.toDouble(),
      bio: json['bio']?.toString(),
      isAvailable: (json['is_available'] as bool?) ?? true,
      isActive: (json['is_active'] as bool?) ?? true,
    );
  }
}

class BookableSlot {
  final String time;
  final String iso;
  final bool available;

  BookableSlot({required this.time, required this.iso, required this.available});

  factory BookableSlot.fromJson(Map<String, dynamic> json) {
    return BookableSlot(
      time: json['time']?.toString() ?? '',
      iso: json['iso']?.toString() ?? '',
      available: (json['available'] as bool?) ?? false,
    );
  }
}

class DiscoveryState {
  final List<HospitalModel> hospitals;
  final List<DoctorModel> doctors;
  final bool isLoading;
  final String? error;

  const DiscoveryState({
    this.hospitals = const [],
    this.doctors = const [],
    this.isLoading = false,
    this.error,
  });

  DiscoveryState copyWith({
    List<HospitalModel>? hospitals,
    List<DoctorModel>? doctors,
    bool? isLoading,
    String? error,
    bool clearError = false,
  }) {
    return DiscoveryState(
      hospitals: hospitals ?? this.hospitals,
      doctors: doctors ?? this.doctors,
      isLoading: isLoading ?? this.isLoading,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class DiscoveryNotifier extends StateNotifier<DiscoveryState> {
  DiscoveryNotifier() : super(const DiscoveryState());

  Future<void> fetchAll({String? search, String? specialisation, String? hospitalId}) async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final hospResp = await DioClient.instance.get<List<dynamic>>(
        '/api/hospitals',
        queryParameters: {
          if (search != null && search.isNotEmpty) 'search': search,
        },
      );
      final docResp = await DioClient.instance.get<List<dynamic>>(
        '/api/doctors',
        queryParameters: {
          'active_only': true,
          if (search != null && search.isNotEmpty) 'search': search,
          if (specialisation != null && specialisation.isNotEmpty && specialisation != 'All')
            'specialisation': specialisation,
          if (hospitalId != null && hospitalId.isNotEmpty) 'hospital_id': hospitalId,
        },
      );
      final hospitals = (hospResp.data ?? [])
          .map((e) => HospitalModel.fromJson(e as Map<String, dynamic>))
          .toList();
      final doctors = (docResp.data ?? [])
          .map((e) => DoctorModel.fromJson(e as Map<String, dynamic>))
          .where((d) => d.isActive)
          .toList();
      state = state.copyWith(isLoading: false, hospitals: hospitals, doctors: doctors);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }

  Future<List<BookableSlot>> fetchSlots(String doctorId, String dateStr) async {
    final resp = await DioClient.instance.get<Map<String, dynamic>>(
      '/api/doctors/$doctorId/slots',
      queryParameters: {'date': dateStr},
    );
    final rawSlots = (resp.data?['slots'] as List<dynamic>?) ?? [];
    return rawSlots
        .map((e) => BookableSlot.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<void> bookAppointment({
    required String doctorUserId,
    required String hospitalId,
    required String scheduledAtIso,
    required String reason,
  }) async {
    await DioClient.instance.post<dynamic>(
      '/api/appointments',
      data: {
        'doctor_id': doctorUserId,
        'hospital_id': hospitalId,
        'scheduled_at': scheduledAtIso,
        'reason': reason,
      },
    );
  }
}

final discoveryProvider =
    StateNotifierProvider<DiscoveryNotifier, DiscoveryState>(
  (_) => DiscoveryNotifier(),
);
