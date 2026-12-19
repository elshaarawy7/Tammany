import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/feat/auth/presentation/widgets/register_page_body.dart';

void main() {
  testWidgets(
    'register form validates required fields and toggles password visibility',
    (tester) async {
      await tester.pumpWidget(const MaterialApp(home: RegisterPageBody()));

      expect(find.text('إنشاء حساب جديد'), findsOneWidget);
      expect(find.text('إنشاء حساب'), findsOneWidget);

      await tester.ensureVisible(find.text('إنشاء حساب').last);
      await tester.tap(find.text('إنشاء حساب').last);
      await tester.pumpAndSettle();

      expect(find.text('من فضلك أدخل الاسم الكامل'), findsOneWidget);
      expect(find.text('من فضلك أدخل البريد الإلكتروني'), findsOneWidget);
      expect(find.text('من فضلك أدخل كلمة السر'), findsOneWidget);
      expect(find.text('من فضلك أكد كلمة السر'), findsOneWidget);

      final passwordField = tester.widget<EditableText>(
        find.byType(EditableText).at(2),
      );
      expect(passwordField.obscureText, isTrue);

      await tester.ensureVisible(find.byIcon(Icons.visibility_outlined).first);
      await tester.tap(find.byIcon(Icons.visibility_outlined).first);
      await tester.pump();

      final visiblePasswordField = tester.widget<EditableText>(
        find.byType(EditableText).at(2),
      );
      expect(visiblePasswordField.obscureText, isFalse);
    },
  );
}
