import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/feat/first_aid/data/datasource/first_aid_local_datasource.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/data/repo/first_aid_repo.dart';
import 'package:tamenny/feat/first_aid/domain/usecase/get_first_aid_items_usecase.dart';
import 'package:tamenny/feat/first_aid/presentation/cubit/first_aid_cubit.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_details_body.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_page_body.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('FirstAidItem parsing', () {
    test('parses numbered steps and extracts donts without breaking steps', () {
      final item = FirstAidItem.fromJson({
        'id': 'FA_TEST',
        'tag': 'Burns',
        'language': 'ar',
        'specialty': 'First Aid',
        'urgency_level': 'Emergency',
        'question': 'الحروق',
        'content':
            '1) أبعد المصاب عن مصدر الحرق. 2) برّد المكان بماء جارٍ 20 دقيقة. 3) لا تفرك الحرق ولا تضع معجون أسنان.',
        'source_name': 'test',
        'source_url': 'https://example.com',
      });

      expect(item.isEmergency, isTrue);
      expect(item.steps.length, 3);
      expect(item.steps.first, 'أبعد المصاب عن مصدر الحرق.');
      expect(item.donts, ['لا تفرك الحرق ولا تضع معجون أسنان.']);
    });

    test('uses explicit donts from JSON when present', () {
      final item = FirstAidItem.fromJson({
        'id': 'FA_TEST_2',
        'tag': 'Burns',
        'language': 'ar',
        'specialty': 'First Aid',
        'urgency_level': 'Moderate',
        'question': 'الحروق',
        'content': '1. برّد المكان بالماء.',
        'donts': ['ماتحطش تلج ولا معجون أسنان.'],
        'source_name': 'test',
        'source_url': '',
      });

      expect(item.isEmergency, isFalse);
      expect(item.steps, ['برّد المكان بالماء.']);
      expect(item.donts, ['ماتحطش تلج ولا معجون أسنان.']);
    });
  });

  group('FirstAid offline data layer', () {
    test('loads real JSON asset, caches it, and filters by language == ar', () async {
      final datasource = FirstAidLocalDatasourceImpl();
      final repo = FirstAidRepoImpl(datasource);

      final arResult = await repo.getFirstAidItems(language: 'ar');
      final enResult = await repo.getFirstAidItems(language: 'en');

      expect(arResult.isRight(), isTrue);
      expect(enResult.isRight(), isTrue);

      arResult.fold(
        (_) => fail('Expected Right for ar'),
        (items) {
          expect(items, isNotEmpty);
          expect(items.every((item) => item.language == 'ar'), isTrue);
        },
      );

      enResult.fold(
        (_) => fail('Expected Right for en'),
        (items) {
          expect(items, isNotEmpty);
          expect(items.every((item) => item.language == 'en'), isTrue);
        },
      );
    });
  });

  group('FirstAid widgets', () {
    testWidgets(
      'FirstAidPageBody displays offline badge, live search, empty state, and onItemTap',
      (tester) async {
        final datasource = FirstAidLocalDatasourceImpl();
        final repo = FirstAidRepoImpl(datasource);
        final cubit = FirstAidCubit(GetFirstAidItemsUseCase(repo));
        FirstAidItem? tappedItem;

        await tester.pumpWidget(
          MaterialApp(
            home: Directionality(
              textDirection: TextDirection.rtl,
              child: Scaffold(
                body: BlocProvider.value(
                  value: cubit,
                  child: FirstAidPageBody(
                    onItemTap: (item) => tappedItem = item,
                  ),
                ),
              ),
            ),
          ),
        );

        await cubit.loadFirstAidItems();
        await tester.pumpAndSettle();

        expect(find.text('الإسعافات الأولية'), findsOneWidget);
        expect(find.text('متاح بدون إنترنت'), findsOneWidget);
        expect(find.text('كل الحالات'), findsOneWidget);
        expect(find.text('حالات حرجة - اتصل 123 الأول'), findsNothing);

        await tester.enterText(find.byType(TextField), 'Cuts');
        await tester.pumpAndSettle();

        expect(
          find.text('كيف أتصرف في حالة الجروح البسيطة أو القطع؟'),
          findsOneWidget,
        );

        await tester.tap(
          find.text('كيف أتصرف في حالة الجروح البسيطة أو القطع؟'),
        );
        await tester.pump();
        expect(tappedItem?.id, 'FA_0001_AR');

        await tester.enterText(find.byType(TextField), 'xyznonexistent123');
        await tester.pumpAndSettle();
        expect(find.text('لا توجد حالات مطابقة لبحثك'), findsOneWidget);

        await cubit.close();
      },
    );

    testWidgets(
      'FirstAidDetailsBody shows emergency banner, steps, and hides empty donts',
      (tester) async {
        const emergencyItem = FirstAidItem(
          id: 'FA_EMG',
          tag: 'Burns',
          language: 'ar',
          specialty: 'First Aid',
          urgencyLevel: 'Emergency',
          question: 'الحروق',
          content: '1) أبعد المصاب. 2) لا تضع معجون أسنان.',
          sourceName: '',
          sourceUrl: '',
        );

        await tester.pumpWidget(
          const MaterialApp(
            home: Directionality(
              textDirection: TextDirection.rtl,
              child: Scaffold(
                body: FirstAidDetailsBody(item: emergencyItem),
              ),
            ),
          ),
        );

        expect(find.text('الحروق'), findsOneWidget);
        expect(find.text('اتصل 123'), findsOneWidget);
        expect(find.text('اعمل إيه خطوة بخطوة'), findsOneWidget);
        expect(find.text('1'), findsOneWidget);
        expect(find.text('2'), findsOneWidget);
        expect(find.text('ماتعملش'), findsOneWidget);

        const infoItem = FirstAidItem(
          id: 'FA_INFO',
          tag: 'General',
          language: 'ar',
          specialty: 'First Aid',
          urgencyLevel: 'Informational',
          question: 'إرشادات عامة',
          content: '1) اغسل يديك جيدًا.',
          sourceName: '',
          sourceUrl: '',
        );

        await tester.pumpWidget(
          const MaterialApp(
            home: Directionality(
              textDirection: TextDirection.rtl,
              child: Scaffold(
                body: FirstAidDetailsBody(item: infoItem),
              ),
            ),
          ),
        );

        expect(find.text('اتصل 123'), findsNothing);
        expect(find.text('ماتعملش'), findsNothing);
      },
    );
  });
}
