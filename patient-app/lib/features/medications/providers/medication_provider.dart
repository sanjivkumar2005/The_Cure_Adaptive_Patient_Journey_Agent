import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class AdherenceRecord {
  final DateTime date;
  final bool taken;

  AdherenceRecord({required this.date, required this.taken});

  factory AdherenceRecord.fromJson(Map<String, dynamic> json) {
    return AdherenceRecord(
      date: json['date'] != null
          ? DateTime.tryParse(json['date'].toString()) ?? DateTime.now()
          : DateTime.now(),
      taken: (json['taken'] as bool?) ?? false,
    );
  }
}

class MedicationSchedule {
  final String id;
  final String medicationName;
  final String dosage;
  final String frequency;
  final DateTime startDate;
  final DateTime? endDate;
  final bool isActive;
  final DateTime? nextDoseTime;
  final List<AdherenceRecord> adherenceHistory;

  MedicationSchedule({
    required this.id,
    required this.medicationName,
    required this.dosage,
    required this.frequency,
    required this.startDate,
    this.endDate,
    required this.isActive,
    this.nextDoseTime,
    this.adherenceHistory = const [],
  });

  factory MedicationSchedule.fromJson(Map<String, dynamic> json) {
    final adherence = (json['adherence_history'] as List<dynamic>? ?? [])
        .map((e) => AdherenceRecord.fromJson(e as Map<String, dynamic>))
        .toList();

    return MedicationSchedule(
      id: json['id']?.toString() ?? '',
      medicationName: json['medication_name']?.toString() ?? '',
      dosage: json['dosage']?.toString() ?? '',
      frequency: json['frequency']?.toString() ?? '',
      startDate: json['start_date'] != null
          ? DateTime.tryParse(json['start_date'].toString()) ?? DateTime.now()
          : DateTime.now(),
      endDate: json['end_date'] != null
          ? DateTime.tryParse(json['end_date'].toString())
          : null,
      isActive: (json['is_active'] as bool?) ?? true,
      nextDoseTime: json['next_dose_time'] != null
          ? DateTime.tryParse(json['next_dose_time'].toString())
          : null,
      adherenceHistory: adherence,
    );
  }

  /// Compute next dose time based on frequency and start date.
  DateTime computeNextDoseTime() {
    if (nextDoseTime != null) return nextDoseTime!;
    final now = DateTime.now();
    final freq = frequency.toLowerCase();
    if (freq.contains('twice') || freq.contains('2')) {
      // twice daily: 8 AM and 8 PM
      final morning = DateTime(now.year, now.month, now.day, 8, 0);
      final evening = DateTime(now.year, now.month, now.day, 20, 0);
      if (now.isBefore(morning)) return morning;
      if (now.isBefore(evening)) return evening;
      return morning.add(const Duration(days: 1));
    }
    // once daily: 9 AM
    final dose = DateTime(now.year, now.month, now.day, 9, 0);
    if (now.isBefore(dose)) return dose;
    return dose.add(const Duration(days: 1));
  }
}

class MedicationState {
  final List<MedicationSchedule> schedules;
  final bool isLoading;
  final String? error;

  const MedicationState({
    this.schedules = const [],
    this.isLoading = false,
    this.error,
  });

  List<MedicationSchedule> get active =>
      schedules.where((s) => s.isActive).toList();

  MedicationState copyWith({
    List<MedicationSchedule>? schedules,
    bool? isLoading,
    String? error,
    bool clearError = false,
  }) {
    return MedicationState(
      schedules: schedules ?? this.schedules,
      isLoading: isLoading ?? this.isLoading,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class MedicationNotifier extends StateNotifier<MedicationState> {
  MedicationNotifier() : super(const MedicationState()) {
    fetchSchedules();
  }

  Future<void> fetchSchedules() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      // The backend returns a plain JSON array of schedules.
      final response = await DioClient.instance
          .get<List<dynamic>>('/api/medications/schedules/my');
      final items = ((response.data ?? []) as List<dynamic>)
          .map((e) => MedicationSchedule.fromJson(e as Map<String, dynamic>))
          .toList();
      state = state.copyWith(isLoading: false, schedules: items);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }

  Future<bool> markAsTaken(String scheduleId) async {
    try {
      await DioClient.instance.post<dynamic>(
        '/api/medications/adherence',
        data: {
          'schedule_id': scheduleId,
          'was_taken': true,
          'status': 'taken',
          'taken_at': DateTime.now().toIso8601String(),
        },
      );
      await fetchSchedules();
      return true;
    } catch (e) {
      state = state.copyWith(error: e.toString());
      return false;
    }
  }

  Future<bool> markAsMissed(String scheduleId) async {
    try {
      await DioClient.instance.post<dynamic>(
        '/api/medications/adherence',
        data: {
          'schedule_id': scheduleId,
          'was_taken': false,
          'status': 'missed',
          'taken_at': DateTime.now().toIso8601String(),
        },
      );
      await fetchSchedules();
      return true;
    } catch (e) {
      state = state.copyWith(error: e.toString());
      return false;
    }
  }
}

final medicationProvider =
    StateNotifierProvider<MedicationNotifier, MedicationState>(
  (_) => MedicationNotifier(),
);
