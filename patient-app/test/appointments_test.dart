import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/features/appointments/providers/appointment_provider.dart';
import 'package:the_cure/features/appointments/screens/appointments_screen.dart';

void main() {
  group('AppointmentsScreen', () {
    testWidgets('renders empty state when no appointments',
        (WidgetTester tester) async {
      // Override the provider with an empty state notifier
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            appointmentProvider.overrideWith(
              (ref) => _TestAppointmentNotifier(),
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
      expect(find.textContaining('No upcoming appointments'), findsOneWidget);
    });
  });
}

/// Test notifier that provides empty state without making network calls.
class _TestAppointmentNotifier extends AppointmentNotifier {
  _TestAppointmentNotifier() : super() {
    // Override the initial state to prevent the auto-fetch in parent constructor
    state = const AppointmentState(isLoading: false);
  }

  @override
  Future<void> fetchAppointments() async {
    // No-op for testing - don't make network calls
    state = state.copyWith(isLoading: false, clearError: true);
  }
}
