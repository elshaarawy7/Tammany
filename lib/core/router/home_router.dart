import 'package:go_router/go_router.dart';
import 'package:tamenny/feat/first_aid/presentation/pages/first_aid_page.dart';

abstract class HomeRouter {
  static const String firstAidPage = '/FirstAidPage';

  static final GoRouter router = GoRouter(
    routes: [
      GoRoute(
        path: firstAidPage,
        builder: (context, state) =>   FirstAidPage(),
      ),
    ],
  );
}
