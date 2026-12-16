import 'package:go_router/go_router.dart';
import 'package:tamenny/feat/auth/presentation/screens/login_page.dart';
import 'package:tamenny/feat/auth/presentation/screens/register_page.dart';import 'package:tamenny/feat/home/presentation/pages/home_page.dart';


abstract class AuthRouter {
  static const String login = '/login';
  static const String register = '/register';
  static const String homePage = '/homePage'; 
  

  static final GoRouter router = GoRouter(
    initialLocation: homePage,
    routes: [
      GoRoute(path: login, builder: (context, state) => const LoginPage()),
      GoRoute(
        path: register,
        builder: (context, state) => const RegisterPage(),
      ), 
      GoRoute(
        path: homePage , 
        builder: (context , state) => const HomePage(),          
      )
    ],
  );
}
