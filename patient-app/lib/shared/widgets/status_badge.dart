import 'package:flutter/material.dart';

class StatusBadge extends StatelessWidget {
  final String status;

  const StatusBadge({super.key, required this.status});

  Color _colorForStatus(String s) {
    switch (s.toLowerCase()) {
      case 'pending':
        return const Color(0xFFF59E0B);
      case 'approved':
      case 'confirmed':
      case 'completed':
      case 'active':
      case 'verified':
        return const Color(0xFF10B981);
      case 'rejected':
      case 'cancelled':
      case 'missed':
        return const Color(0xFFEF4444);
      case 'scheduled':
        return const Color(0xFF0EA5E9);
      default:
        return const Color(0xFF64748B);
    }
  }

  String _labelForStatus(String s) {
    switch (s.toLowerCase()) {
      case 'pending':
        return 'Pending';
      case 'approved':
        return 'Approved';
      case 'rejected':
        return 'Rejected';
      case 'confirmed':
        return 'Confirmed';
      case 'completed':
        return 'Completed';
      case 'cancelled':
        return 'Cancelled';
      case 'active':
        return 'Active';
      case 'scheduled':
        return 'Scheduled';
      case 'verified':
        return 'Verified';
      case 'pending_verification':
        return 'Pending Verification';
      default:
        return s
            .split('_')
            .map(
              (w) =>
                  w.isEmpty ? w : w[0].toUpperCase() + w.substring(1),
            )
            .join(' ');
    }
  }

  @override
  Widget build(BuildContext context) {
    final color = _colorForStatus(status);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withOpacity(0.12),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        _labelForStatus(status),
        style: TextStyle(
          color: color,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}
