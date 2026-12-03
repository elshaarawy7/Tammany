import 'package:go_router/go_router.dart';
import 'package:tamenny/feat/auth/presentation/screens/login_page.dart';

abstract class AuthRouter {
  static const String login = '/login';

   static final GoRouter router = GoRouter(
    initialLocation: login,
    routes: [
      GoRoute(
        path: login,
        builder: (context, state) => const LoginPage(),
      )
    ]
   );
}