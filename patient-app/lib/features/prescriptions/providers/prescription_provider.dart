import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';
import '../../auth/providers/auth_provider.dart';

class MedicationItem {
  final String name;
  final String dosage;
  final String frequency;
  final String? duration;
  final bool isUncertain;

  MedicationItem({
    required this.name,
    required this.dosage,
    required this.frequency,
    this.duration,
    this.isUncertain = false,
  });

  factory MedicationItem.fromJson(Map<String, dynamic> json) {
    return MedicationItem(
      name: json['name']?.toString() ?? '',
      dosage: json['dosage']?.toString() ?? '',
      frequency: json['frequency']?.toString() ?? '',
      duration: json['duration']?.toString(),
      isUncertain: (json['is_uncertain'] as bool?) ?? false,
    );
  }
}

class Prescription {
  final String id;
  final String doctorName;
  final DateTime issuedDate;
  final String verificationStatus;
  final double confidence;
  final List<MedicationItem> medications;
  final String rawOcrText;

  Prescription({
    required this.id,
    required this.doctorName,
    required this.issuedDate,
    required this.verificationStatus,
    required this.confidence,
    required this.medications,
    required this.rawOcrText,
  });

  List<MedicationItem> get safeMeds => medications;

  String get medicinesCountLabel =>
      '${medications.length} medicine${medications.length == 1 ? '' : 's'}';

  factory Prescription.fromJson(Map<String, dynamic> json) {
    final rawMeds = (json['medicines'] as List<dynamic>? ??
            json['medications'] as List<dynamic>? ??
            (json['structured_data']
                    as Map<String, dynamic>?)?['medications'] as List<dynamic>? ??
            []);
    final meds = rawMeds
        .map((e) => MedicationItem.fromJson({
              ...(e as Map<String, dynamic>),
              'name': e['name'] ?? e['medicine_name'] ?? '',
            }))
        .toList();

    // Backend confidence_score is 0–100; the app works with a 0–1 fraction.
    final rawConfidence = (json['confidence_score'] as num?)?.toDouble();
    final confidence = rawConfidence == null ? 0.0 : rawConfidence / 100.0;

    final isVerified = json['is_verified'] as bool? ?? false;

    return Prescription(
      id: json['id']?.toString() ?? '',
      doctorName: json['doctor_name']?.toString() ??
          json['doctor']?['name']?.toString() ??
          'Your doctor',
      issuedDate: json['issued_date'] != null
          ? DateTime.tryParse(json['issued_date'].toString()) ?? DateTime.now()
          : (json['created_at'] != null
              ? DateTime.tryParse(json['created_at'].toString()) ?? DateTime.now()
              : DateTime.now()),
      verificationStatus: json['verification_status']?.toString() ??
          (isVerified ? 'verified' : 'pending_verification'),
      confidence: confidence,
      medications: meds,
      rawOcrText: json['raw_ocr_text']?.toString() ?? '',
    );
  }
}

class PrescriptionState {
  final List<Prescription> prescriptions;
  final bool isLoading;
  final String? error;

  const PrescriptionState({
    this.prescriptions = const [],
    this.isLoading = false,
    this.error,
  });

  PrescriptionState copyWith({
    List<Prescription>? prescriptions,
    bool? isLoading,
    String? error,
    bool clearError = false,
  }) {
    return PrescriptionState(
      prescriptions: prescriptions ?? this.prescriptions,
      isLoading: isLoading ?? this.isLoading,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class PrescriptionNotifier extends StateNotifier<PrescriptionState> {
  final Ref _ref;

  PrescriptionNotifier(this._ref) : super(const PrescriptionState()) {
    fetchPrescriptions();
  }

  Future<void> fetchPrescriptions() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final response = await DioClient.instance.get<List<dynamic>>(
        '/api/prescriptions/my',
      );
      final items = ((response.data ?? []) as List<dynamic>)
          .map((e) => Prescription.fromJson(e as Map<String, dynamic>))
          .toList();
      state = state.copyWith(isLoading: false, prescriptions: items);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }
}

final prescriptionProvider =
    StateNotifierProvider<PrescriptionNotifier, PrescriptionState>(
  (ref) => PrescriptionNotifier(ref),
);
