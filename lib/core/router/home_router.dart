import 'package:go_router/go_router.dart';
import 'package:tamenny/feat/first_aid/presentation/pages/first_aid_page.dart';
import 'package:tamenny/navbar.dart';

abstract class HomeRouter {
  static const String firstAidPage = '/FirstAidPage';
  static const String navBarPage = '/navBarPage';

  static final List<RouteBase> routes = [
    GoRoute(
      path: firstAidPage,
      builder: (context, state) => const FirstAidPage(),
    ),
    GoRoute(
      path: navBarPage,
      builder: (context, state) => const AppNavBar(initialIndex: 0),
    ),
  ];
}
