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
      assessmentText: analysis['assessment']?.toString() ?? '',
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
      final response = await DioClient.instance.post<Map<String, dynamic>>(
        '/api/symptoms',
        data: {
          'description': description,
          'severity': severity,
          'language': language,
          'voice_used': voiceUsed,
        },
      );
      final analysis = SymptomAnalysis.fromJson(
        response.data as Map<String, dynamic>,
      );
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
      final response = await DioClient.instance.get<Map<String, dynamic>>(
        '/api/symptoms/my-history',
        queryParameters: {'page': page, 'limit': 20},
      );
      final data = response.data as Map<String, dynamic>;
      final items =
          (data['items'] as List<dynamic>? ?? data['symptoms'] as List<dynamic>? ?? [])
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
