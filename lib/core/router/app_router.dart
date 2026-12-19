import 'package:go_router/go_router.dart';
import 'package:tamenny/core/router/auth_router.dart';
import 'package:tamenny/core/router/home_router.dart';

abstract class AppRouter {
  static final GoRouter router = GoRouter(
    initialLocation: AuthRouter.login,
    routes: [
      ...AuthRouter.routes,
      ...HomeRouter.routes,
    ],
  );
}
