import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class SymptomAnalysis {
  final String id;
  final String urgencyLevel;
  final String assessmentText;
  final List<String> recommendedActions;

  SymptomAnalysis({
    required this.id,
    required this.urgencyLevel,
    required this.assessmentText,
    required this.recommendedActions,
  });

  factory SymptomAnalysis.fromJson(Map<String, dynamic> json) {
    final analysis =
        json['analysis'] as Map<String, dynamic>? ?? json;
    return SymptomAnalysis(
      id: json['id']?.toString() ?? '',
      urgencyLevel: analysis['urgency_level']?.toString() ?? 'low',
      assessmentText: analysis['agent_assessment']?.toString() ??
          analysis['assessment']?.toString() ??
          '',
      recommendedActions:
          (analysis['recommended_actions'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          [],
    );
  }
}

class SymptomEntry {
  final String id;
  final String description;
  final int severity;
  final DateTime reportedAt;
  final SymptomAnalysis? analysis;

  SymptomEntry({
    required this.id,
    required this.description,
    required this.severity,
    required this.reportedAt,
    this.analysis,
  });

  factory SymptomEntry.fromJson(Map<String, dynamic> json) {
    return SymptomEntry(
      id: json['id']?.toString() ?? '',
      description: json['description']?.toString() ?? '',
      severity: (json['severity'] as num?)?.toInt() ?? 1,
      reportedAt:
          json['reported_at'] != null
              ? DateTime.tryParse(json['reported_at'].toString()) ??
                  DateTime.now()
              : DateTime.now(),
      analysis:
          json['analysis'] != null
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
    required String language,
    required bool voiceUsed,
  }) async {
    state = state.copyWith(isSubmitting: true, clearError: true);
    try {
      // The backend creates the symptom and runs the AI analysis in the
      // background, so we submit, then refresh the history to pick up
      // the analysis when it is ready.
      await DioClient.instance.post<dynamic>(
        '/api/symptoms',
        data: {
          'description': description,
          'severity': severity,
          'language_used': language,
          'voice_input_used': voiceUsed,
        },
      );
      await getHistory();
      final latest = state.history
          .where((e) => e.analysis != null)
          .firstOrNull;
      final analysis = latest?.analysis;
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
      // The backend returns a plain JSON array of symptom entries.
      final response = await DioClient.instance.get<List<dynamic>>(
        '/api/symptoms/my-history',
        queryParameters: {'page': page, 'limit': 20},
      );
      final items = ((response.data ?? []) as List<dynamic>)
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
