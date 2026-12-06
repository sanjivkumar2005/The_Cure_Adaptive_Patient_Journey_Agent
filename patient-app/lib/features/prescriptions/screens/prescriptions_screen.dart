import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../providers/prescription_provider.dart';
import '../../../shared/widgets/empty_state_view.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../shared/widgets/status_badge.dart';
import '../../../app/theme.dart';

class PrescriptionsScreen extends ConsumerWidget {
  const PrescriptionsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(prescriptionProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Prescriptions')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/prescriptions/upload'),
        icon: const Icon(Icons.upload_file),
        label: const Text('Upload Rx'),
      ),
      body: state.isLoading
          ? const Center(child: CircularProgressIndicator())
          : state.error != null
          ? ErrorView(
            message: state.error!,
            onRetry: () =>
                ref.read(prescriptionProvider.notifier).fetchPrescriptions(),
          )
          : state.prescriptions.isEmpty
          ? const EmptyStateView(
            message: 'No prescriptions yet. Tap Upload Rx to add one.',
            icon: Icons.description_outlined,
          )
          : RefreshIndicator(
            onRefresh: () =>
                ref.read(prescriptionProvider.notifier).fetchPrescriptions(),
            child: ListView.builder(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 90),
              itemCount: state.prescriptions.length,
              itemBuilder: (context, index) {
                final prescription = state.prescriptions[index];
                final confidencePct = (prescription.confidence * 100).round();

                return Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(16),
                    onTap: () => context.push('/prescriptions/${prescription.id}'),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  prescription.doctorName,
                                  style: Theme.of(context).textTheme.titleSmall?.copyWith(
                                    fontWeight: FontWeight.w600,
                                    color: AppTheme.textPrimary,
                                  ),
                                ),
                              ),
                              StatusBadge(status: prescription.verificationStatus),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(
                            '${DateFormat('dd MMM yyyy').format(prescription.issuedDate)} • ${prescription.medicinesCountLabel}',
                            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: AppTheme.textSecondary,
                            ),
                          ),
                          if (confidencePct > 0) ...[
                            const SizedBox(height: 6),
                            Text(
                              'OCR Confidence: $confidencePct%',
                              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                color: prescription.confidence < 0.6
                                    ? const Color(0xFFF59E0B)
                                    : AppTheme.medicalTeal,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
    );
  }
}
