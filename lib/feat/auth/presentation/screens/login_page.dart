import 'package:flutter/widgets.dart';
import 'package:tamenny/feat/auth/presentation/widgets/login_page_body.dart';

class LoginPage extends StatelessWidget {
  const LoginPage({super.key}); 

  static const String routeName = '/login';

  @override
  Widget build(BuildContext context) {
    return LoginPageBody();
  }
}