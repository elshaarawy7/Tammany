import 'package:flutter/widgets.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/core/server/getit_server.dart';
import 'package:tamenny/feat/auth/presentation/cubit/regester/regester_cubit.dart';
import 'package:tamenny/feat/auth/presentation/widgets/register_page_body.dart';

class RegisterPage extends StatelessWidget {
  const RegisterPage({super.key});

  static const String routeName = '/register';

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (context) => getIt<RegisterCubit>(),
      child: const RegisterPageBody(),
    );
  }
}
