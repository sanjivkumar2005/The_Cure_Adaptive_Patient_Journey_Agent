import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/features/symptoms/screens/symptom_report_screen.dart';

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

      // Find and tap Analyze Symptoms button
      final submitBtn = find.text('Analyze Symptoms');
      expect(submitBtn, findsOneWidget);
      await tester.ensureVisible(submitBtn);
      await tester.tap(submitBtn);
      await tester.pump();

      // Expect validation error text
      expect(
        find.text('Please select or describe your symptoms.'),
        findsOneWidget,
      );
    });
  });
}
