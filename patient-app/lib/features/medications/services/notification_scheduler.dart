import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/timezone.dart' as tz;
import '../providers/medication_provider.dart';
import '../../../core/notifications/notification_service.dart';

class NotificationScheduler {
  static Future<void> scheduleForAll(
    List<MedicationSchedule> schedules,
  ) async {
    for (final schedule in schedules) {
      if (!schedule.isActive) continue;
      await scheduleForSchedule(schedule);
    }
  }

  static Future<void> scheduleForSchedule(
    MedicationSchedule schedule,
  ) async {
    final notifId = schedule.id.hashCode.abs();

    // Cancel existing before rescheduling
    await NotificationService.plugin.cancel(notifId);

    final nextDose = schedule.computeNextDoseTime();
    final tzNextDose = tz.TZDateTime.from(nextDose, tz.local);

    if (tzNextDose.isBefore(tz.TZDateTime.now(tz.local))) return;

    const androidDetails = AndroidNotificationDetails(
      'medication_reminders',
      'Medication Reminders',
      importance: Importance.high,
      priority: Priority.high,
    );

    const details = NotificationDetails(android: androidDetails);

    await NotificationService.plugin.zonedSchedule(
      notifId,
      schedule.medicationName,
      'Time to take ${schedule.dosage}',
      tzNextDose,
      details,
      androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
      uiLocalNotificationDateInterpretation:
          UILocalNotificationDateInterpretation.absoluteTime,
      matchDateTimeComponents: DateTimeComponents.time,
    );
  }

  static Future<void> cancelForSchedule(String scheduleId) async {
    final notifId = scheduleId.hashCode.abs();
    await NotificationService.plugin.cancel(notifId);
  }
}
