import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../../auth/providers/auth_provider.dart';
import '../../appointments/providers/appointment_provider.dart';
import '../../medications/providers/medication_provider.dart';
import '../../prescriptions/providers/prescription_provider.dart';
import '../providers/journey_provider.dart';
import '../../../app/theme.dart';
import '../../../core/api/dio_client.dart';
import '../../../core/notifications/notification_service.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  List<Map<String, dynamic>> _notifications = [];

  @override
  void initState() {
    super.initState();
    NotificationService.startPolling();
    _loadNotifications();
  }

  @override
  void dispose() {
    NotificationService.stopPolling();
    super.dispose();
  }

  Future<void> _loadNotifications() async {
    try {
      final resp = await DioClient.instance.get<List<dynamic>>(
        '/api/notifications',
        queryParameters: {'unread': false},
      );
      if (mounted) {
        setState(() {
          _notifications = (resp.data ?? [])
              .map((e) => Map<String, dynamic>.from(e as Map))
              .toList();
        });
      }
    } catch (_) {}
  }

  Future<void> _refresh() async {
    await Future.wait([
      ref.read(journeyProvider.notifier).fetchJourney(),
      ref.read(appointmentProvider.notifier).fetchAppointments(),
      ref.read(medicationProvider.notifier).fetchSchedules(),
      ref.read(prescriptionProvider.notifier).fetchPrescriptions(),
      _loadNotifications(),
    ]);
  }

  String _greeting() {
    final hour = DateTime.now().hour;
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  }

  void _showNotificationsSheet() {
    showModalBottomSheet<void>(
      context: context,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Notifications',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                TextButton(
                  onPressed: () async {
                    await DioClient.instance.put<dynamic>('/api/notifications/read-all');
                    await _loadNotifications();
                    if (ctx.mounted) Navigator.pop(ctx);
                  },
                  child: const Text('Mark all read'),
                ),
              ],
            ),
            const Divider(),
            if (_notifications.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 24),
                child: Center(child: Text('No notifications yet.')),
              )
            else
              SizedBox(
                height: 280,
                child: ListView.separated(
                  itemCount: _notifications.length,
                  separatorBuilder: (_, __) => const Divider(height: 1),
                  itemBuilder: (_, i) {
                    final n = _notifications[i];
                    return ListTile(
                      leading: Icon(
                        Icons.notifications_active_outlined,
                        color: (n['is_read'] == true)
                            ? AppTheme.textSecondary
                            : AppTheme.medicalBlue,
                      ),
                      title: Text(
                        n['title']?.toString() ?? 'Notification',
                        style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                      ),
                      subtitle: Text(
                        n['message']?.toString() ?? '',
                        style: const TextStyle(fontSize: 12),
                      ),
                    );
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authProvider);
    final journeyState = ref.watch(journeyProvider);
    final apptState = ref.watch(appointmentProvider);
    final medState = ref.watch(medicationProvider);
    final rxState = ref.watch(prescriptionProvider);

    final firstName = (authState.user?.name ?? '').trim().split(' ').first;
    final displayName = firstName.isNotEmpty ? firstName : 'there';
    final unreadCount = _notifications.where((n) => n['is_read'] != true).length;
    final nextAppt = apptState.upcoming.firstOrNull;
    final activeMeds = medState.active;

    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: _refresh,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              // Header
              Row(
                children: [
                  CircleAvatar(
                    radius: 22,
                    backgroundColor: AppTheme.softBlue,
                    child: Text(
                      displayName[0].toUpperCase(),
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: AppTheme.deepBlue,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${_greeting()}, $displayName',
                          style: const TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        if (authState.user?.patientNumber != null)
                          Text(
                            'ID: ${authState.user!.patientNumber}',
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppTheme.textSecondary,
                            ),
                          ),
                      ],
                    ),
                  ),
                  Stack(
                    children: [
                      IconButton(
                        icon: const Icon(Icons.notifications_outlined),
                        onPressed: _showNotificationsSheet,
                      ),
                      if (unreadCount > 0)
                        Positioned(
                          right: 8,
                          top: 8,
                          child: Container(
                            padding: const EdgeInsets.all(4),
                            decoration: const BoxDecoration(
                              color: Color(0xFFEF4444),
                              shape: BoxShape.circle,
                            ),
                            child: Text(
                              unreadCount > 9 ? '9+' : '$unreadCount',
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 10,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Search bar jumping to Doctor/Hospital discovery
              InkWell(
                onTap: () => context.push('/doctors'),
                borderRadius: BorderRadius.circular(14),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: AppTheme.border),
                  ),
                  child: const Row(
                    children: [
                      Icon(Icons.search, color: AppTheme.textSecondary),
                      SizedBox(width: 10),
                      Text(
                        'Search doctors, specialties, hospitals…',
                        style: TextStyle(color: AppTheme.textSecondary, fontSize: 14),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),

              // Journey Status Banner
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [AppTheme.deepBlue, AppTheme.medicalBlue, AppTheme.medicalTeal],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(18),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.route_rounded, color: Colors.white, size: 28),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Patient Journey Status',
                            style: TextStyle(color: Colors.white70, fontSize: 12),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            journeyState.displayPhase,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 16,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                    ),
                    ElevatedButton(
                      onPressed: () => context.push('/symptoms/new'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.white,
                        foregroundColor: AppTheme.deepBlue,
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      ),
                      child: const Text('Check Symptoms', style: TextStyle(fontSize: 12)),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),

              // Quick Actions Grid
              const Text(
                'Quick Actions',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
              ),
              const SizedBox(height: 10),
              GridView.count(
                crossAxisCount: 3,
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
                childAspectRatio: 1.05,
                children: [
                  _QuickCard(
                    icon: Icons.mic_rounded,
                    label: 'Symptom\nChecker',
                    color: AppTheme.medicalBlue,
                    onTap: () => context.push('/symptoms/new'),
                  ),
                  _QuickCard(
                    icon: Icons.person_search_outlined,
                    label: 'Find\nDoctors',
                    color: AppTheme.medicalTeal,
                    onTap: () => context.push('/doctors'),
                  ),
                  _QuickCard(
                    icon: Icons.local_hospital_outlined,
                    label: 'Hospitals\nDirectory',
                    color: const Color(0xFF6366F1),
                    onTap: () => context.push('/hospitals'),
                  ),
                  _QuickCard(
                    icon: Icons.calendar_today_outlined,
                    label: 'Book\nVisit',
                    color: const Color(0xFF0284C7),
                    onTap: () => context.push('/book-appointment'),
                  ),
                  _QuickCard(
                    icon: Icons.upload_file_outlined,
                    label: 'Upload\nPrescription',
                    color: const Color(0xFFF59E0B),
                    onTap: () => context.push('/prescriptions/upload'),
                  ),
                  _QuickCard(
                    icon: Icons.shield_outlined,
                    label: 'Insurance\n& Claims',
                    color: const Color(0xFF0D9488),
                    onTap: () => context.push('/insurance'),
                  ),
                ],
              ),
              const SizedBox(height: 20),

              // Upcoming Appointment Card (Real Data)
              const Text(
                'Next Appointment',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
              ),
              const SizedBox(height: 8),
              if (nextAppt == null)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.calendar_month, color: AppTheme.medicalBlue),
                    title: const Text('No upcoming appointments'),
                    subtitle: const Text('Book a consultation with an available doctor'),
                    trailing: TextButton(
                      onPressed: () => context.push('/book-appointment'),
                      child: const Text('Book'),
                    ),
                  ),
                )
              else
                Card(
                  child: ListTile(
                    leading: const CircleAvatar(
                      backgroundColor: AppTheme.softBlue,
                      child: Icon(Icons.medical_services, color: AppTheme.medicalBlue),
                    ),
                    title: Text(
                      nextAppt.doctorName,
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text(
                      '${nextAppt.hospitalName}\n${DateFormat('dd MMM yyyy, hh:mm a').format(nextAppt.dateTime)}',
                    ),
                    isThreeLine: true,
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.push('/appointments/${nextAppt.id}'),
                  ),
                ),
              const SizedBox(height: 16),

              // Medication & Prescriptions Summary (Real Data)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Active Medications',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                  ),
                  TextButton(
                    onPressed: () => context.push('/medications'),
                    child: const Text('View all'),
                  ),
                ],
              ),
              if (activeMeds.isEmpty)
                const Card(
                  child: ListTile(
                    leading: Icon(Icons.medication_outlined, color: AppTheme.textSecondary),
                    title: Text('No active medications'),
                    subtitle: Text('Upload a prescription to auto-schedule reminders'),
                  ),
                )
              else
                ...activeMeds.take(2).map(
                  (m) => Card(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: ListTile(
                      leading: const Icon(Icons.medication, color: AppTheme.medicalTeal),
                      title: Text('${m.medicationName} ${m.dosage}', style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: Text('${m.frequency} • Next: ${DateFormat('hh:mm a').format(m.computeNextDoseTime())}'),
                      onTap: () => context.push('/medications/${m.id}'),
                    ),
                  ),
                ),

              if (rxState.prescriptions.isNotEmpty) ...[
                const SizedBox(height: 12),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Recent Prescriptions',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                    TextButton(
                      onPressed: () => context.push('/prescriptions'),
                      child: const Text('See all'),
                    ),
                  ],
                ),
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.description_outlined, color: AppTheme.medicalBlue),
                    title: Text(rxState.prescriptions.first.doctorName),
                    subtitle: Text(
                      '${rxState.prescriptions.first.medicinesCountLabel} • ${DateFormat('dd MMM yyyy').format(rxState.prescriptions.first.issuedDate)}',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => context.push('/prescriptions/${rxState.prescriptions.first.id}'),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _QuickCard extends StatelessWidget {
  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;

  const _QuickCard({
    required this.icon,
    required this.label,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: AppTheme.border),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: color.withOpacity(0.12),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: color, size: 22),
            ),
            const SizedBox(height: 6),
            Text(
              label,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 11.5,
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
                height: 1.2,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
