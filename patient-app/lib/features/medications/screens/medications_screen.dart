import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../providers/medication_provider.dart';
import '../services/notification_scheduler.dart';
import '../../../shared/widgets/app_button.dart';
import '../../../shared/widgets/empty_state_view.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../app/theme.dart';

class MedicationsScreen extends ConsumerStatefulWidget {
  const MedicationsScreen({super.key});

  @override
  ConsumerState<MedicationsScreen> createState() => _MedicationsScreenState();
}

class _MedicationsScreenState extends ConsumerState<MedicationsScreen> {
  final Set<String> _markingIds = {};

  @override
  void initState() {
    super.initState();
    // Schedule notifications after initial load
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final schedules = ref.read(medicationProvider).schedules;
      if (schedules.isNotEmpty) {
        NotificationScheduler.scheduleForAll(schedules);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(medicationProvider);

    // Schedule on data refresh
    ref.listen<MedicationState>(medicationProvider, (prev, next) {
      if (!next.isLoading && next.schedules.isNotEmpty) {
        NotificationScheduler.scheduleForAll(next.schedules);
      }
    });

    return Scaffold(
      appBar: AppBar(title: const Text('My Medications')),
      body: state.isLoading
          ? const Center(child: CircularProgressIndicator())
          : state.error != null
          ? ErrorView(
            message: state.error!,
            onRetry: () =>
                ref.read(medicationProvider.notifier).fetchSchedules(),
          )
          : state.schedules.isEmpty
          ? const EmptyStateView(
            message: 'No medication schedules yet.',
            icon: Icons.medication_outlined,
          )
          : ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: state.schedules.length,
            itemBuilder: (context, index) {
              final schedule = state.schedules[index];
              final isMarking = _markingIds.contains(schedule.id);

              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: InkWell(
                  borderRadius: BorderRadius.circular(12),
                  onTap: () =>
                      context.go('/medications/${schedule.id}'),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                schedule.medicationName,
                                style: Theme.of(
                                  context,
                                ).textTheme.titleSmall?.copyWith(
                                  fontWeight: FontWeight.bold,
                                  color: schedule.isActive
                                      ? AppTheme.textPrimary
                                      : AppTheme.textSecondary,
                                ),
                              ),
                            ),
                            if (!schedule.isActive)
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                  vertical: 3,
                                ),
                                decoration: BoxDecoration(
                                  color: const Color(0xFFE2E8F0),
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: const Text(
                                  'Completed',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: Color(0xFF64748B),
                                  ),
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${schedule.dosage} · ${schedule.frequency}',
                          style: Theme.of(
                            context,
                          ).textTheme.bodySmall?.copyWith(
                            color: schedule.isActive
                                ? AppTheme.textSecondary
                                : const Color(0xFF94A3B8),
                          ),
                        ),
                        if (schedule.isActive) ...[
                          const SizedBox(height: 8),
                          Row(
                            children: [
                              Icon(
                                Icons.access_alarm,
                                size: 14,
                                color: AppTheme.medicalBlue,
                              ),
                              const SizedBox(width: 4),
                              Text(
                                'Next dose: ${DateFormat('hh:mm a, dd MMM').format(schedule.computeNextDoseTime())}',
                                style: Theme.of(
                                  context,
                                ).textTheme.bodySmall?.copyWith(
                                  color: AppTheme.medicalBlue,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 10),
                          AppButton(
                            label: 'Mark as Taken',
                            isLoading: isMarking,
                            onPressed: () async {
                              setState(
                                () => _markingIds.add(schedule.id),
                              );
                              await ref
                                  .read(medicationProvider.notifier)
                                  .markAsTaken(schedule.id);
                              setState(
                                () =>
                                    _markingIds.remove(schedule.id),
                              );
                            },
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
    );
  }
}
