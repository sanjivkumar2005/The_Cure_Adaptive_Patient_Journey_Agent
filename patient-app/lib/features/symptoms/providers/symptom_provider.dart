import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class SymptomAnalysis {
  final String id;
  final String urgencyLevel;
  final String assessmentText;
  final List<String> recommendedActions;
  final String? recommendedSpecialty;
  final bool emergencyWarning;
  final List<Map<String, dynamic>> recommendedDoctors;
  final List<Map<String, dynamic>> recommendedHospitals;

  SymptomAnalysis({
    required this.id,
    required this.urgencyLevel,
    required this.assessmentText,
    required this.recommendedActions,
    this.recommendedSpecialty,
    this.emergencyWarning = false,
    this.recommendedDoctors = const [],
    this.recommendedHospitals = const [],
  });

  factory SymptomAnalysis.fromJson(
    Map<String, dynamic> json, {
    List<Map<String, dynamic>>? doctors,
    List<Map<String, dynamic>>? hospitals,
  }) {
    final analysis = json['analysis'] as Map<String, dynamic>? ?? json;
    return SymptomAnalysis(
      id: analysis['id']?.toString() ?? json['id']?.toString() ?? '',
      urgencyLevel: analysis['urgency_level']?.toString() ?? 'low',
      assessmentText: analysis['agent_assessment']?.toString() ??
          analysis['assessment']?.toString() ??
          '',
      recommendedActions:
          (analysis['recommended_actions'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
      recommendedSpecialty: analysis['recommended_specialty']?.toString(),
      emergencyWarning: (analysis['emergency_warning'] as bool?) ?? false,
      recommendedDoctors: doctors ?? [],
      recommendedHospitals: hospitals ?? [],
    );
  }
}

class SymptomEntry {
  final String id;
  final String description;
  final int severity;
  final String? duration;
  final DateTime reportedAt;
  final SymptomAnalysis? analysis;

  SymptomEntry({
    required this.id,
    required this.description,
    required this.severity,
    this.duration,
    required this.reportedAt,
    this.analysis,
  });

  factory SymptomEntry.fromJson(Map<String, dynamic> json) {
    final rawSev = json['severity_score'] ?? json['severity'];
    int sev = 5;
    if (rawSev is num) {
      sev = rawSev.toInt();
    } else if (rawSev is String) {
      sev = switch (rawSev.toLowerCase()) {
        'mild' => 3,
        'moderate' => 5,
        'severe' => 8,
        'critical' => 10,
        _ => int.tryParse(rawSev) ?? 5,
      };
    }

    return SymptomEntry(
      id: json['id']?.toString() ?? '',
      description: json['description']?.toString() ?? '',
      severity: sev,
      duration: json['duration']?.toString(),
      reportedAt: json['reported_at'] != null
          ? DateTime.tryParse(json['reported_at'].toString()) ?? DateTime.now()
          : DateTime.now(),
      analysis: json['analysis'] != null
          ? SymptomAnalysis.fromJson(json['analysis'] as Map<String, dynamic>)
          : null,
    );
  }
}

class SymptomState {
  final List<SymptomEntry> history;
  final SymptomAnalysis? lastAnalysis;
  final bool isLoading;
  final bool isSubmitting;
  final String? error;

  const SymptomState({
    this.history = const [],
    this.lastAnalysis,
    this.isLoading = false,
    this.isSubmitting = false,
    this.error,
  });

  SymptomState copyWith({
    List<SymptomEntry>? history,
    SymptomAnalysis? lastAnalysis,
    bool? isLoading,
    bool? isSubmitting,
    String? error,
    bool clearError = false,
    bool clearAnalysis = false,
  }) {
    return SymptomState(
      history: history ?? this.history,
      lastAnalysis: clearAnalysis ? null : (lastAnalysis ?? this.lastAnalysis),
      isLoading: isLoading ?? this.isLoading,
      isSubmitting: isSubmitting ?? this.isSubmitting,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class SymptomNotifier extends StateNotifier<SymptomState> {
  SymptomNotifier() : super(const SymptomState());

  Future<SymptomAnalysis?> submitSymptom({
    required String description,
    required int severity,
    String? duration,
    List<String>? selectedSymptoms,
    required String language,
    required bool voiceUsed,
  }) async {
    state = state.copyWith(isSubmitting: true, clearError: true);
    try {
      final resp = await DioClient.instance.post<Map<String, dynamic>>(
        '/api/symptoms',
        data: {
          'description': description,
          'severity': severity,
          if (duration != null) 'duration': duration,
          if (selectedSymptoms != null) 'selected_symptoms': selectedSymptoms,
          'language_used': language,
          'voice_input_used': voiceUsed,
        },
      );
      final data = resp.data ?? {};
      final docs = ((data['recommended_doctors'] as List<dynamic>?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      final hosps = ((data['recommended_hospitals'] as List<dynamic>?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      final analysis = data['analysis'] != null
          ? SymptomAnalysis.fromJson(
              data['analysis'] as Map<String, dynamic>,
              doctors: docs,
              hospitals: hosps,
            )
          : null;

      await getHistory();
      state = state.copyWith(isSubmitting: false, lastAnalysis: analysis);
      return analysis;
    } catch (e) {
      state = state.copyWith(isSubmitting: false, error: e.toString());
      return null;
    }
  }

  Future<void> getHistory({int page = 1}) async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final response = await DioClient.instance.get<List<dynamic>>(
        '/api/symptoms/my-history',
        queryParameters: {'page': page, 'limit': 20},
      );
      final items = (response.data ?? [])
          .map((e) => SymptomEntry.fromJson(e as Map<String, dynamic>))
          .toList();
      state = state.copyWith(isLoading: false, history: items);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }
}

final symptomProvider = StateNotifierProvider<SymptomNotifier, SymptomState>(
  (_) => SymptomNotifier(),
);
