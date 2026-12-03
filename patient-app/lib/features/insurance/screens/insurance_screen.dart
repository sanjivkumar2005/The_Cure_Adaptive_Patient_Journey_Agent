import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../providers/insurance_provider.dart';
import '../../../shared/widgets/empty_state_view.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../shared/widgets/status_badge.dart';
import '../../../app/theme.dart';

class InsuranceScreen extends ConsumerWidget {
  const InsuranceScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(insuranceProvider);

    if (state.isLoading) {
      return const Scaffold(
        appBar: null,
        body: Center(child: CircularProgressIndicator()),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('My Insurance')),
      floatingActionButton: FloatingActionButton.extended(
        icon: const Icon(Icons.add),
        label: const Text('Submit Claim'),
        onPressed: () {
          // Navigate to claim submission - placeholder
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Claim submission coming soon.')),
          );
        },
      ),
      body: state.error != null
          ? ErrorView(
            message: state.error!,
            onRetry: () => ref.read(insuranceProvider.notifier).fetchAll(),
          )
          : RefreshIndicator(
            onRefresh: () =>
                ref.read(insuranceProvider.notifier).fetchAll(),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 100),
              children: [
                // Active policy card
                if (state.activePolicy != null)
                  _PolicyCard(policy: state.activePolicy!)
                else
                  const EmptyStateView(
                    message: 'No active insurance policy.',
                    icon: Icons.shield_outlined,
                  ),
                const SizedBox(height: 20),

                // Claims section
                Text(
                  'Claims',
                  style: Theme.of(context).textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 10),

                if (state.claims.isEmpty)
                  const EmptyStateView(
                    message: 'No claims submitted yet.',
                    icon: Icons.receipt_outlined,
                  )
                else
                  ...state.claims.map(
                    (claim) => _ClaimCard(claim: claim),
                  ),
              ],
            ),
          ),
    );
  }
}

class _PolicyCard extends StatelessWidget {
  final InsurancePolicy policy;

  const _PolicyCard({required this.policy});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE2E8F0)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  Icon(Icons.shield, color: AppTheme.medicalBlue, size: 20),
                  const SizedBox(width: 8),
                  Text(
                    'Active Policy',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w600,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                ],
              ),
              StatusBadge(status: policy.isActive ? 'active' : 'inactive'),
            ],
          ),
          const Divider(height: 16),
          _PolicyRow(
            label: 'Policy Number',
            value: policy.policyNumber,
          ),
          const SizedBox(height: 6),
          _PolicyRow(
            label: 'Coverage Type',
            value: policy.coverageType,
          ),
          const SizedBox(height: 6),
          _PolicyRow(
            label: 'Valid Until',
            value: DateFormat('dd MMM yyyy').format(policy.validUntil),
          ),
        ],
      ),
    );
  }
}

class _PolicyRow extends StatelessWidget {
  final String label;
  final String value;

  const _PolicyRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
            color: AppTheme.textSecondary,
          ),
        ),
        Text(
          value,
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
            fontWeight: FontWeight.w600,
            color: AppTheme.textPrimary,
          ),
        ),
      ],
    );
  }
}

class _ClaimCard extends StatelessWidget {
  final InsuranceClaim claim;

  const _ClaimCard({required this.claim});

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () => context.go('/insurance/claims/${claim.id}'),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Claim #${claim.id.length > 8 ? claim.id.substring(0, 8) : claim.id}',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Amount: \$${claim.amountClaimed.toStringAsFixed(2)}',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: AppTheme.textSecondary,
                      ),
                    ),
                    Text(
                      DateFormat('dd MMM yyyy').format(claim.submittedDate),
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
              StatusBadge(status: claim.status),
            ],
          ),
        ),
      ),
    );
  }
}
