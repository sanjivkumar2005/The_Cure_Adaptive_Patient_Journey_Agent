import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../providers/prescription_provider.dart';
import '../widgets/ocr_result_widget.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../app/theme.dart';

class PrescriptionDetailScreen extends ConsumerWidget {
  final String prescriptionId;

  const PrescriptionDetailScreen({super.key, required this.prescriptionId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(prescriptionProvider);
    final prescription =
        state.prescriptions
            .where((p) => p.id == prescriptionId)
            .firstOrNull;

    if (state.isLoading) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    if (prescription == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Prescription')),
        body: const ErrorView(message: 'Prescription not found.'),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Prescription Details')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header info
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    prescription.doctorName,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    DateFormat('dd MMM yyyy').format(prescription.issuedDate),
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // Medications
            Text(
              'Medications',
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 10),
            if (prescription.medications.isEmpty)
              Text(
                'No medication data extracted.',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: AppTheme.textSecondary,
                ),
              )
            else
              ...prescription.medications.map(
                (med) => _MedicationCard(medication: med),
              ),

            const SizedBox(height: 20),

            // OCR result
            OcrResultWidget(
              rawText: prescription.rawOcrText,
              confidence: prescription.confidence,
            ),
          ],
        ),
      ),
    );
  }
}

class _MedicationCard extends StatelessWidget {
  final MedicationItem medication;

  const _MedicationCard({required this.medication});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: medication.isUncertain
            ? const Color(0xFFFEF3C7)
            : Colors.white,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: medication.isUncertain
              ? const Color(0xFFF59E0B)
              : const Color(0xFFE2E8F0),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  medication.name,
                  style: Theme.of(context).textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textPrimary,
                  ),
                ),
              ),
              if (medication.isUncertain)
                Icon(
                  Icons.warning_amber,
                  size: 18,
                  color: const Color(0xFFF59E0B),
                ),
            ],
          ),
          const SizedBox(height: 6),
          _InfoRow(label: 'Dosage', value: medication.dosage),
          const SizedBox(height: 2),
          _InfoRow(label: 'Frequency', value: medication.frequency),
          if (medication.duration != null) ...[
            const SizedBox(height: 2),
            _InfoRow(label: 'Duration', value: medication.duration!),
          ],
          if (medication.isUncertain) ...[
            const SizedBox(height: 8),
            Text(
              'Needs review by doctor',
              style: TextStyle(
                fontSize: 12,
                color: const Color(0xFFB45309),
                fontStyle: FontStyle.italic,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  final String label;
  final String value;

  const _InfoRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Text(
          '$label: ',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
            color: AppTheme.textSecondary,
            fontWeight: FontWeight.w500,
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: AppTheme.textPrimary,
            ),
          ),
        ),
      ],
    );
  }
}
