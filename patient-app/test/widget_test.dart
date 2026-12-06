import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/app/app.dart';

void main() {
  testWidgets('App smoke test - builds without throwing', (WidgetTester tester) async {
    await tester.pumpWidget(
      const ProviderScope(
        child: TheCureApp(),
      ),
    );
    await tester.pump(const Duration(seconds: 2));
    // App renders without crash
    expect(find.byType(ProviderScope), findsOneWidget);
  });
}
