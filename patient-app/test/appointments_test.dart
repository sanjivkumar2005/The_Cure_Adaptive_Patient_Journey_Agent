import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/features/appointments/providers/appointment_provider.dart';
import 'package:the_cure/features/appointments/screens/appointments_screen.dart';

void main() {
  group('AppointmentsScreen', () {
    testWidgets('renders empty state when no appointments',
        (WidgetTester tester) async {
      // Override the provider with a notifier that immediately sets empty state
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            appointmentProvider.overrideWith(
              (_) => _EmptyAppointmentNotifier(),
            ),
          ],
          child: const MaterialApp(
            home: AppointmentsScreen(),
          ),
        ),
      );

      // Let the widget tree settle
      await tester.pump();
      await tester.pump();

      // The Upcoming tab should display the empty state message
      expect(find.text('No upcoming appointments.'), findsOneWidget);
    });
  });
}

/// Appointment notifier that holds empty state without calling the API.
class _EmptyAppointmentNotifier extends AppointmentNotifier {
  _EmptyAppointmentNotifier() : super._skipInit();

  @override
  Future<void> fetchAppointments() async {
    // No-op; state is already set to empty in _skipInit
  }
}
