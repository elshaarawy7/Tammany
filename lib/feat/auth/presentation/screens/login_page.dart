import 'package:flutter/widgets.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/core/server/getit_server.dart';
import 'package:tamenny/feat/auth/presentation/cubit/login/login_cubit.dart';
import 'package:tamenny/feat/auth/presentation/widgets/login_page_body.dart';

class LoginPage extends StatelessWidget {
  const LoginPage({super.key});

  static const String routeName = '/login';

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (context) => getIt<LoginCubit>(),
      child: const LoginPageBody(),
    );
  }
}
