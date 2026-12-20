import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/server/getit_server.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_page_body.dart';

/// Root Profile screen displaying the authenticated user's account details.
class ProfilePage extends StatelessWidget {
  const ProfilePage({
    super.key,
    this.onBackTap,
  });

  static const String route = '/profilePage';

  final VoidCallback? onBackTap;

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => getIt<ProfileCubit>()..getProfile(),
      child: Scaffold(
        backgroundColor: AppColors.scaffoldBackground,
        body: SafeArea(
          child: ProfilePageBody(onBackTap: onBackTap),
        ),
      ),
    );
  }
}
