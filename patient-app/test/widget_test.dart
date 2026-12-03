import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/main.dart';

void main() {
  testWidgets('App smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const TheCureApp());
    expect(find.text('THE CURE – Patient App'), findsOneWidget);
  });
}
