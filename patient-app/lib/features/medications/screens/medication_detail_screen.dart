import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../providers/medication_provider.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../app/theme.dart';

class MedicationDetailScreen extends ConsumerWidget {
  final String scheduleId;

  const MedicationDetailScreen({super.key, required this.scheduleId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(medicationProvider);
    final schedule =
        state.schedules.where((s) => s.id == scheduleId).firstOrNull;

    if (state.isLoading) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    if (schedule == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Medication')),
        body: const ErrorView(message: 'Medication schedule not found.'),
      );
    }

    return Scaffold(
      appBar: AppBar(title: Text(schedule.medicationName)),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Info card
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFE2E8F0)),
              ),
              child: Column(
                children: [
                  _DetailRow(label: 'Dosage', value: schedule.dosage),
                  const Divider(height: 16),
                  _DetailRow(label: 'Frequency', value: schedule.frequency),
                  const Divider(height: 16),
                  _DetailRow(
                    label: 'Start Date',
                    value: DateFormat('dd MMM yyyy').format(schedule.startDate),
                  ),
                  if (schedule.endDate != null) ...[
                    const Divider(height: 16),
                    _DetailRow(
                      label: 'End Date',
                      value:
                          DateFormat('dd MMM yyyy').format(schedule.endDate!),
                    ),
                  ],
                  const Divider(height: 16),
                  _DetailRow(
                    label: 'Status',
                    value: schedule.isActive ? 'Active' : 'Completed',
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // 7-day adherence grid
            Text(
              '7-Day Adherence',
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 10),
            _AdherenceGrid(schedule: schedule),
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

class _AdherenceGrid extends StatelessWidget {
  final MedicationSchedule schedule;

  const _AdherenceGrid({required this.schedule});

  @override
  Widget build(BuildContext context) {
    final today = DateTime.now();
    final days = List.generate(7, (i) {
      return DateTime(today.year, today.month, today.day - 6 + i);
    });

    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: days.map((day) {
        final isFuture = day.isAfter(today);
        final adherence = schedule.adherenceHistory.where((a) {
          return a.date.year == day.year &&
              a.date.month == day.month &&
              a.date.day == day.day;
        }).firstOrNull;

        Color dotColor;
        IconData icon;
        if (isFuture) {
          dotColor = const Color(0xFFE2E8F0);
          icon = Icons.circle;
        } else if (adherence?.taken == true) {
          dotColor = const Color(0xFF10B981);
          icon = Icons.check_circle;
        } else {
          dotColor = const Color(0xFFEF4444);
          icon = Icons.cancel;
        }

        return Column(
          children: [
            Icon(icon, color: dotColor, size: 20),
            const SizedBox(height: 4),
            Text(
              DateFormat('E').format(day),
              style: Theme.of(context).textTheme.labelSmall?.copyWith(
                color: AppTheme.textSecondary,
                fontSize: 10,
              ),
            ),
          ],
        );
      }).toList(),
    );
  }
}
