import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../providers/medication_provider.dart';
import '../services/notification_scheduler.dart';
import '../../../core/api/dio_client.dart';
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
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final schedules = ref.read(medicationProvider).schedules;
      if (schedules.isNotEmpty) {
        NotificationScheduler.scheduleForAll(schedules);
      }
    });
  }

  Future<void> _askSideEffects(String medName) async {
    final qCtrl = TextEditingController();
    String? answer;
    String? disclaimer;
    bool asking = false;

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setS) => AlertDialog(
          title: Text('Ask About $medName'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                TextField(
                  controller: qCtrl,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    labelText: 'Your question',
                    hintText: 'e.g. Can this cause drowsiness or stomach upset?',
                  ),
                ),
                if (asking) ...[
                  const SizedBox(height: 12),
                  const LinearProgressIndicator(),
                ],
                if (answer != null) ...[
                  const SizedBox(height: 12),
                  Text(answer!, style: const TextStyle(fontSize: 13)),
                  if (disclaimer != null) ...[
                    const SizedBox(height: 8),
                    Text(
                      disclaimer!,
                      style: const TextStyle(
                        fontSize: 11,
                        color: AppTheme.textSecondary,
                        fontStyle: FontStyle.italic,
                      ),
                    ),
                  ],
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Close'),
            ),
            ElevatedButton(
              onPressed: asking
                  ? null
                  : () async {
                      if (qCtrl.text.trim().isEmpty) return;
                      setS(() => asking = true);
                      try {
                        final resp = await DioClient.instance.post<Map<String, dynamic>>(
                          '/api/medications/side-effects',
                          data: {
                            'medication_name': medName,
                            'question': qCtrl.text.trim(),
                          },
                        );
                        setS(() {
                          answer = resp.data?['answer']?.toString();
                          disclaimer = resp.data?['disclaimer']?.toString();
                        });
                      } catch (e) {
                        setS(() => answer = e.toString());
                      } finally {
                        setS(() => asking = false);
                      }
                    },
              child: const Text('Ask AI'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(medicationProvider);

    ref.listen<MedicationState>(medicationProvider, (prev, next) {
      if (!next.isLoading && next.schedules.isNotEmpty) {
        NotificationScheduler.scheduleForAll(next.schedules);
      }
    });

    return Scaffold(
      appBar: AppBar(title: const Text('Medication Schedule')),
      body: state.isLoading
          ? const Center(child: CircularProgressIndicator())
          : state.error != null
          ? ErrorView(
            message: state.error!,
            onRetry: () => ref.read(medicationProvider.notifier).fetchSchedules(),
          )
          : state.schedules.isEmpty
          ? const EmptyStateView(
            message: 'No medication schedules yet.',
            icon: Icons.medication_outlined,
          )
          : RefreshIndicator(
            onRefresh: () => ref.read(medicationProvider.notifier).fetchSchedules(),
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: state.schedules.length,
              itemBuilder: (context, index) {
                final schedule = state.schedules[index];
                final isMarking = _markingIds.contains(schedule.id);

                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(16),
                    onTap: () => context.push('/medications/${schedule.id}'),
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
                                  style: Theme.of(context).textTheme.titleSmall?.copyWith(
                                    fontWeight: FontWeight.bold,
                                    color: schedule.isActive
                                        ? AppTheme.textPrimary
                                        : AppTheme.textSecondary,
                                  ),
                                ),
                              ),
                              IconButton(
                                icon: const Icon(Icons.help_outline, size: 20, color: AppTheme.medicalBlue),
                                tooltip: 'Ask side effects',
                                onPressed: () => _askSideEffects(schedule.medicationName),
                              ),
                            ],
                          ),
                          Text(
                            '${schedule.dosage} · ${schedule.frequency}',
                            style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
                          ),
                          if (schedule.isActive) ...[
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                const Icon(Icons.access_alarm, size: 14, color: AppTheme.medicalBlue),
                                const SizedBox(width: 4),
                                Text(
                                  'Next dose: ${DateFormat('hh:mm a, dd MMM').format(schedule.computeNextDoseTime())}',
                                  style: const TextStyle(
                                    fontSize: 12,
                                    color: AppTheme.medicalBlue,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Expanded(
                                  child: AppButton(
                                    label: 'Mark Taken',
                                    isLoading: isMarking,
                                    onPressed: () async {
                                      setState(() => _markingIds.add(schedule.id));
                                      await ref.read(medicationProvider.notifier).markAsTaken(schedule.id);
                                      setState(() => _markingIds.remove(schedule.id));
                                    },
                                  ),
                                ),
                                const SizedBox(width: 8),
                                OutlinedButton(
                                  onPressed: () async {
                                    await ref.read(medicationProvider.notifier).markAsMissed(schedule.id);
                                  },
                                  child: const Text('Missed'),
                                ),
                              ],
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
