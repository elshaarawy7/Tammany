import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/feat/auth/presentation/widgets/login_page_body.dart';

void main() {
  testWidgets(
    'login form validates credentials and toggles password visibility',
    (tester) async {
      await tester.pumpWidget(const MaterialApp(home: LoginPageBody()));

      expect(find.text('تسجيل الدخول'), findsOneWidget);
      expect(find.text('إنشاء حساب'), findsNothing);

      await tester.tap(find.text('تسجيل الدخول'));
      await tester.pumpAndSettle();

      expect(find.text('من فضلك أدخل البريد الإلكتروني'), findsOneWidget);
      expect(find.text('من فضلك أدخل كلمة السر'), findsOneWidget);

      final passwordField = tester.widget<EditableText>(
        find.byType(EditableText).last,
      );
      expect(passwordField.obscureText, isTrue);

      await tester.tap(find.byIcon(Icons.visibility_outlined));
      await tester.pump();

      final visiblePasswordField = tester.widget<EditableText>(
        find.byType(EditableText).last,
      );
      expect(visiblePasswordField.obscureText, isFalse);
    },
  );
}
