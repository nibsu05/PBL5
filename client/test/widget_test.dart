import 'package:flutter_test/flutter_test.dart';
import 'package:client/app.dart';

void main() {
  testWidgets('PBL5App loads', (WidgetTester tester) async {
    await tester.pumpWidget(const PBL5App());
    expect(find.byType(PBL5App), findsOneWidget);
  });
}
