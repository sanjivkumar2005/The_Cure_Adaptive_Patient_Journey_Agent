import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../providers/insurance_provider.dart';
import '../../../shared/widgets/status_badge.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../app/theme.dart';

class ClaimDetailScreen extends ConsumerWidget {
  final String claimId;

  const ClaimDetailScreen({super.key, required this.claimId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(insuranceProvider);
    final claim =
        state.claims.where((c) => c.id == claimId).firstOrNull;

    if (state.isLoading) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    if (claim == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Claim Details')),
        body: const ErrorView(message: 'Claim not found.'),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Claim Details')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Status
            Row(
              children: [
                Text(
                  'Status: ',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: AppTheme.textSecondary,
                  ),
                ),
                StatusBadge(status: claim.status),
              ],
            ),
            const SizedBox(height: 16),

            // Amounts
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: Column(
                children: [
                  _DetailRow(
                    label: 'Amount Claimed',
                    value: '\$${claim.amountClaimed.toStringAsFixed(2)}',
                  ),
                  if (claim.amountApproved != null) ...[
                    const Divider(height: 16),
                    _DetailRow(
                      label: 'Amount Approved',
                      value:
                          '\$${claim.amountApproved!.toStringAsFixed(2)}',
                    ),
                  ],
                  const Divider(height: 16),
                  _DetailRow(
                    label: 'Submitted',
                    value: DateFormat('dd MMM yyyy').format(
                      claim.submittedDate,
                    ),
                  ),
                  if (claim.resolvedDate != null) ...[
                    const Divider(height: 16),
                    _DetailRow(
                      label: 'Resolved',
                      value: DateFormat('dd MMM yyyy').format(
                        claim.resolvedDate!,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            const SizedBox(height: 20),

            // Timeline
            Text(
              'Timeline',
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 10),
            _TimelineItem(
              label: 'Submitted',
              date: claim.submittedDate,
              isActive: true,
            ),
            if (claim.status != 'pending')
              _TimelineItem(
                label: claim.status == 'approved' ? 'Approved' : 'Rejected',
                date: claim.resolvedDate ?? claim.submittedDate,
                isActive: true,
              ),
          ],
        ),
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;

  const _DetailRow({required this.label, required this.value});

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

class _TimelineItem extends StatelessWidget {
  final String label;
  final DateTime date;
  final bool isActive;

  const _TimelineItem({
    required this.label,
    required this.date,
    this.isActive = false,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Container(
            width: 10,
            height: 10,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: isActive ? AppTheme.medicalBlue : const Color(0xFFCBD5E1),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              label,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: AppTheme.textPrimary,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          Text(
            DateFormat('dd MMM yyyy').format(date),
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: AppTheme.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}
