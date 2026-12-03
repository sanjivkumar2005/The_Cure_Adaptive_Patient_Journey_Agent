import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/api/dio_client.dart';

class InsurancePolicy {
  final String id;
  final String policyNumber;
  final String coverageType;
  final DateTime validUntil;
  final bool isActive;

  InsurancePolicy({
    required this.id,
    required this.policyNumber,
    required this.coverageType,
    required this.validUntil,
    required this.isActive,
  });

  factory InsurancePolicy.fromJson(Map<String, dynamic> json) {
    return InsurancePolicy(
      id: json['id']?.toString() ?? '',
      policyNumber: json['policy_number']?.toString() ?? '',
      coverageType: json['coverage_type']?.toString() ?? '',
      validUntil: json['valid_until'] != null
          ? DateTime.tryParse(json['valid_until'].toString()) ?? DateTime.now()
          : DateTime.now(),
      isActive: (json['is_active'] as bool?) ?? false,
    );
  }
}

class InsuranceClaim {
  final String id;
  final double amountClaimed;
  final double? amountApproved;
  final String status;
  final DateTime submittedDate;
  final DateTime? resolvedDate;

  InsuranceClaim({
    required this.id,
    required this.amountClaimed,
    this.amountApproved,
    required this.status,
    required this.submittedDate,
    this.resolvedDate,
  });

  factory InsuranceClaim.fromJson(Map<String, dynamic> json) {
    return InsuranceClaim(
      id: json['id']?.toString() ?? '',
      amountClaimed: (json['amount_claimed'] as num?)?.toDouble() ?? 0.0,
      amountApproved: (json['amount_approved'] as num?)?.toDouble(),
      status: json['status']?.toString() ?? 'pending',
      submittedDate: json['submitted_date'] != null
          ? DateTime.tryParse(json['submitted_date'].toString()) ??
              DateTime.now()
          : DateTime.now(),
      resolvedDate: json['resolved_date'] != null
          ? DateTime.tryParse(json['resolved_date'].toString())
          : null,
    );
  }
}

class InsuranceState {
  final InsurancePolicy? activePolicy;
  final List<InsuranceClaim> claims;
  final bool isLoading;
  final String? error;

  const InsuranceState({
    this.activePolicy,
    this.claims = const [],
    this.isLoading = false,
    this.error,
  });

  InsuranceState copyWith({
    InsurancePolicy? activePolicy,
    List<InsuranceClaim>? claims,
    bool? isLoading,
    String? error,
    bool clearError = false,
    bool clearPolicy = false,
  }) {
    return InsuranceState(
      activePolicy: clearPolicy ? null : (activePolicy ?? this.activePolicy),
      claims: claims ?? this.claims,
      isLoading: isLoading ?? this.isLoading,
      error: clearError ? null : (error ?? this.error),
    );
  }
}

class InsuranceNotifier extends StateNotifier<InsuranceState> {
  InsuranceNotifier() : super(const InsuranceState()) {
    fetchAll();
  }

  Future<void> fetchAll() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final policyResp = await DioClient.instance
          .get<Map<String, dynamic>>('/api/insurance/policies/my');
      final claimResp = await DioClient.instance
          .get<Map<String, dynamic>>('/api/insurance/claims/my');

      final policyData = policyResp.data as Map<String, dynamic>;
      final claimData = claimResp.data as Map<String, dynamic>;

      final policies = (policyData['items'] as List<dynamic>? ??
              policyData['policies'] as List<dynamic>? ??
              [])
          .map((e) => InsurancePolicy.fromJson(e as Map<String, dynamic>))
          .toList();

      final claims = (claimData['items'] as List<dynamic>? ??
              claimData['claims'] as List<dynamic>? ??
              [])
          .map((e) => InsuranceClaim.fromJson(e as Map<String, dynamic>))
          .toList();

      final activePolicy = policies.where((p) => p.isActive).firstOrNull;

      state = InsuranceState(
        activePolicy: activePolicy,
        claims: claims,
        isLoading: false,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }
}

final insuranceProvider =
    StateNotifierProvider<InsuranceNotifier, InsuranceState>(
  (_) => InsuranceNotifier(),
);
