import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/features/medications/providers/medication_provider.dart';

void main() {
  group('MedicationSchedule.computeNextDoseTime', () {
    test('twice daily schedule returns a future time', () {
      final schedule = MedicationSchedule(
        id: 'schedule-1',
        medicationName: 'Paracetamol',
        dosage: '500mg',
        frequency: 'twice daily',
        startDate: DateTime.now(),
        isActive: true,
      );

      final nextDose = schedule.computeNextDoseTime();

      // Should be in the future (or today)
      expect(nextDose.isAfter(DateTime.now().subtract(const Duration(hours: 1))), isTrue);
    });

    test('once daily schedule returns next 9 AM', () {
      final schedule = MedicationSchedule(
        id: 'schedule-2',
        medicationName: 'Metformin',
        dosage: '500mg',
        frequency: 'once daily',
        startDate: DateTime.now(),
        isActive: true,
      );

      final nextDose = schedule.computeNextDoseTime();

      // Should be at 9 AM of today or tomorrow
      expect(nextDose.hour, equals(9));
      expect(nextDose.minute, equals(0));
      expect(nextDose.isAfter(DateTime.now().subtract(const Duration(hours: 1))), isTrue);
    });

    test('twice daily schedule returns 8 AM or 8 PM', () {
      final schedule = MedicationSchedule(
        id: 'schedule-3',
        medicationName: 'Ibuprofen',
        dosage: '400mg',
        frequency: 'twice daily',
        startDate: DateTime.now(),
        isActive: true,
      );

      final nextDose = schedule.computeNextDoseTime();

      // Result should be either 8 AM or 8 PM
      final validHours = [8, 20];
      expect(validHours.contains(nextDose.hour), isTrue);
    });
  });
}
