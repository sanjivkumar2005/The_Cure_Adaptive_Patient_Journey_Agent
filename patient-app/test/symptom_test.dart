import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/features/symptoms/screens/symptom_report_screen.dart';
import 'package:the_cure/features/symptoms/providers/symptom_provider.dart';

void main() {
  group('SymptomReportScreen', () {
    testWidgets('shows validation error when description is empty',
        (WidgetTester tester) async {
      await tester.pumpWidget(
        const ProviderScope(
          child: MaterialApp(
            home: SymptomReportScreen(),
          ),
        ),
      );

      // Wait for speech init to settle (shows CircularProgressIndicator briefly)
      await tester.pump(const Duration(seconds: 1));
      await tester.pump();

      // Find and tap Submit button
      final submitBtn = find.text('Submit');
      expect(submitBtn, findsOneWidget);
      await tester.tap(submitBtn);
      await tester.pump();

      // Expect validation error text
      expect(
        find.text('Please describe your symptoms before submitting.'),
        findsOneWidget,
      );
    });
  });
}
