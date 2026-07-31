import 'package:flutter_test/flutter_test.dart';
import 'package:signbridge_app/main.dart';

void main() {
  testWidgets('SilentVoice_AI app boots to permission gate', (WidgetTester tester) async {
    await tester.pumpWidget(const SignBridgeApp());
    expect(find.textContaining('SilentVoice_AI'), findsWidgets);
  });
}
