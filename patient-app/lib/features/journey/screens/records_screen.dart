import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../../../app/theme.dart';

class RecordsScreen extends StatelessWidget {
  const RecordsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Health Records')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _RecordTile(
            icon: Icons.description_outlined,
            color: AppTheme.medicalBlue,
            title: 'Prescriptions & OCR',
            subtitle: 'Upload scans, extract medicines, and view doctor prescriptions',
            onTap: () => context.push('/prescriptions'),
          ),
          _RecordTile(
            icon: Icons.medication_outlined,
            color: AppTheme.medicalTeal,
            title: 'Medication Schedule & Reminders',
            subtitle: 'Daily morning/afternoon/night tracker & side-effect Q&A',
            onTap: () => context.push('/medications'),
          ),
          _RecordTile(
            icon: Icons.monitor_heart_outlined,
            color: const Color(0xFF6366F1),
            title: 'Symptom History & AI Triage',
            subtitle: 'Past symptom reports in English & Tamil with AI guidance',
            onTap: () => context.push('/symptoms/history'),
          ),
          _RecordTile(
            icon: Icons.shield_outlined,
            color: const Color(0xFFF59E0B),
            title: 'Insurance & Claims',
            subtitle: 'View active coverage policy and track claim approvals',
            onTap: () => context.push('/insurance'),
          ),
        ],
      ),
    );
  }
}

class _RecordTile extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  const _RecordTile({
    required this.icon,
    required this.color,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        leading: Container(
          width: 46,
          height: 46,
          decoration: BoxDecoration(
            color: color.withOpacity(0.12),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(icon, color: color),
        ),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Text(subtitle, style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}
