import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class JourneyState {
  final String? currentPhase;
  final Map<String, dynamic> agentContext;
  final bool isLoading;
  final String? error;

  const JourneyState({
    this.currentPhase,
    this.agentContext = const {},
    this.isLoading = false,
    this.error,
  });

  JourneyState copyWith({
    String? currentPhase,
    Map<String, dynamic>? agentContext,
    bool? isLoading,
    String? error,
    bool clearError = false,
  }) {
    return JourneyState(
      currentPhase: currentPhase ?? this.currentPhase,
      agentContext: agentContext ?? this.agentContext,
      isLoading: isLoading ?? this.isLoading,
      error: clearError ? null : (error ?? this.error),
    );
  }

  String get displayPhase {
    switch (currentPhase?.toLowerCase()) {
      case 'symptom_assessment':
      case 'symptom_reporting':
        return 'Symptom Assessment';
      case 'appointment_scheduling':
        return 'Scheduling Appointment';
      case 'appointment_confirmed':
        return 'Appointment Confirmed';
      case 'prescription_processing':
        return 'Processing Prescription';
      case 'medication_monitoring':
        return 'Medication Monitoring';
      case 'insurance_coordination':
        return 'Insurance Coordination';
      case 'completed':
        return 'Journey Completed';
      case 'initial':
      case null:
        return 'Getting Started';
      default:
        return currentPhase
                ?.split('_')
                .map(
                  (w) =>
                      w.isEmpty ? w : w[0].toUpperCase() + w.substring(1),
                )
                .join(' ') ??
            'Getting Started';
    }
  }
}

class JourneyNotifier extends StateNotifier<JourneyState> {
  JourneyNotifier() : super(const JourneyState()) {
    fetchJourney();
  }

  Future<void> fetchJourney() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final response = await DioClient.instance
          .get<Map<String, dynamic>>('/api/journey/my');
      final data = response.data as Map<String, dynamic>;
      state = JourneyState(
        currentPhase: data['current_phase']?.toString(),
        agentContext:
            (data['agent_context'] as Map<String, dynamic>?) ?? {},
        isLoading: false,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }

  Future<void> runAgent() async {
    try {
      await DioClient.instance.post<dynamic>('/api/journey/run');
      await fetchJourney();
    } catch (e) {
      state = state.copyWith(error: e.toString());
    }
  }
}

final journeyProvider = StateNotifierProvider<JourneyNotifier, JourneyState>(
  (_) => JourneyNotifier(),
);
