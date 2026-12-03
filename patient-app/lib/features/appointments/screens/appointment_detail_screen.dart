import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../providers/appointment_provider.dart';
import '../../../shared/widgets/status_badge.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../app/theme.dart';

class AppointmentDetailScreen extends ConsumerWidget {
  final String appointmentId;

  const AppointmentDetailScreen({super.key, required this.appointmentId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(appointmentProvider);
    final appointment = state.all.where((a) => a.id == appointmentId).firstOrNull;

    if (state.isLoading) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    if (appointment == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Appointment')),
        body: const ErrorView(message: 'Appointment not found.'),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Appointment Details')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Doctor card
            _InfoCard(
              icon: Icons.person_outline,
              title: 'Doctor',
              content: appointment.doctorName,
            ),
            const SizedBox(height: 12),
            // Hospital card
            _InfoCard(
              icon: Icons.local_hospital_outlined,
              title: 'Hospital',
              content: appointment.hospitalName,
            ),
            const SizedBox(height: 12),
            // Date/time card
            _InfoCard(
              icon: Icons.calendar_today_outlined,
              title: 'Date & Time',
              content: DateFormat('EEEE, dd MMM yyyy – hh:mm a').format(
                appointment.dateTime,
              ),
            ),
            if (appointment.reason != null) ...[
              const SizedBox(height: 12),
              _InfoCard(
                icon: Icons.notes,
                title: 'Reason',
                content: appointment.reason!,
              ),
            ],
            if (appointment.notes != null && appointment.notes!.isNotEmpty) ...[
              const SizedBox(height: 12),
              _InfoCard(
                icon: Icons.comment_outlined,
                title: 'Notes',
                content: appointment.notes!,
              ),
            ],
            const SizedBox(height: 12),
            Row(
              children: [
                Text(
                  'Status: ',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: AppTheme.textSecondary,
                  ),
                ),
                StatusBadge(status: appointment.status),
              ],
            ),
            const SizedBox(height: 24),
            if (appointment.prescriptionId != null)
              SizedBox(
                width: double.infinity,
                child: ElevatedButton.icon(
                  icon: const Icon(Icons.description_outlined),
                  label: const Text('View Prescription'),
                  onPressed: () => context.go(
                    '/prescriptions/${appointment.prescriptionId}',
                  ),
                ),
              ),
            if (appointment.status == 'pending') ...[
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(
                    foregroundColor: const Color(0xFFEF4444),
                    side: const BorderSide(color: Color(0xFFEF4444)),
                  ),
                  onPressed: () async {
                    final confirmed = await showDialog<bool>(
                      context: context,
                      builder: (ctx) => AlertDialog(
                        title: const Text('Cancel Appointment'),
                        content: const Text(
                          'Are you sure you want to cancel this appointment?',
                        ),
                        actions: [
                          TextButton(
                            onPressed: () => Navigator.pop(ctx, false),
                            child: const Text('No'),
                          ),
                          TextButton(
                            onPressed: () => Navigator.pop(ctx, true),
                            child: const Text('Yes, Cancel'),
                          ),
                        ],
                      ),
                    );
                    if (confirmed == true && context.mounted) {
                      final success = await ref
                          .read(appointmentProvider.notifier)
                          .cancelAppointment(appointmentId);
                      if (success && context.mounted) {
                        context.go('/appointments');
                      }
                    }
                  },
                  child: const Text('Cancel Appointment'),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _InfoCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String content;

  const _InfoCard({
    required this.icon,
    required this.title,
    required this.content,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: const Color(0xFFE2E8F0)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 18, color: AppTheme.medicalBlue),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(
                    color: AppTheme.textSecondary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  content,
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: AppTheme.textPrimary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
