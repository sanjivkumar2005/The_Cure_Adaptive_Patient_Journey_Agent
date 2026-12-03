import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class Appointment {
  final String id;
  final String doctorName;
  final String hospitalName;
  final DateTime dateTime;
  final String status;
  final String? reason;
  final String? notes;
  final String? prescriptionId;

  Appointment({
    required this.id,
    required this.doctorName,
    required this.hospitalName,
    required this.dateTime,
    required this.status,
    this.reason,
    this.notes,
    this.prescriptionId,
  });

  factory Appointment.fromJson(Map<String, dynamic> json) {
    return Appointment(
      id: json['id']?.toString() ?? '',
      doctorName: json['doctor_name']?.toString() ??
          json['doctor']?['name']?.toString() ??
          'Unknown Doctor',
      hospitalName: json['hospital_name']?.toString() ??
          json['hospital']?['name']?.toString() ??
          'Unknown Hospital',
      dateTime: json['scheduled_at'] != null
          ? DateTime.tryParse(json['scheduled_at'].toString()) ?? DateTime.now()
          : (json['created_at'] != null
              ? DateTime.tryParse(json['created_at'].toString()) ??
                  DateTime.now()
              : DateTime.now()),
      status: json['status']?.toString() ?? 'pending',
      reason: json['reason']?.toString(),
      notes: json['notes']?.toString(),
      prescriptionId: json['prescription_id']?.toString(),
    );
  }

  bool get isUpcoming =>
      dateTime.isAfter(DateTime.now()) && status != 'cancelled';
}

class AppointmentState {
  final List<Appointment> all;
  final bool isLoading;
  final String? error;

  const AppointmentState({
    this.all = const [],
    this.isLoading = false,
    this.error,
  });

  List<Appointment> get upcoming =>
      all.where((a) => a.isUpcoming).toList()
        ..sort((a, b) => a.dateTime.compareTo(b.dateTime));

  List<Appointment> get past =>
      all.where((a) => !a.isUpcoming).toList()
        ..sort((a, b) => b.dateTime.compareTo(a.dateTime));

  AppointmentState copyWith({
    List<Appointment>? all,
    bool? isLoading,
    String? error,
    bool clearError = false,
  }) {
    return AppointmentState(
      all: all ?? this.all,
      isLoading: isLoading ?? this.isLoading,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class AppointmentNotifier extends StateNotifier<AppointmentState> {
  AppointmentNotifier() : super(const AppointmentState()) {
    fetchAppointments();
  }

  /// Named constructor for tests — initialises with empty state without
  /// triggering a network fetch.
  AppointmentNotifier._skipInit() : super(const AppointmentState());

  Future<void> fetchAppointments() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      // The backend returns a plain JSON array of appointments.
      final response = await DioClient.instance
          .get<List<dynamic>>('/api/appointments/my');
      final items = ((response.data ?? []) as List<dynamic>)
          .map((e) => Appointment.fromJson(e as Map<String, dynamic>))
          .toList();
      state = state.copyWith(isLoading: false, all: items);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }

  Future<bool> cancelAppointment(String id) async {
    try {
      await DioClient.instance.delete<dynamic>('/api/appointments/$id');
      await fetchAppointments();
      return true;
    } catch (e) {
      state = state.copyWith(error: e.toString());
      return false;
    }
  }
}

final appointmentProvider =
    StateNotifierProvider<AppointmentNotifier, AppointmentState>(
  (_) => AppointmentNotifier(),
);
