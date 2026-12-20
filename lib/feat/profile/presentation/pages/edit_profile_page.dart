import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/server/getit_server.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/widgets/edit_profile_page_body.dart';

/// Screen for editing the authenticated user's profile details.
class EditProfilePage extends StatelessWidget {
  const EditProfilePage({super.key, this.user});

  static const String route = '/editProfilePage';

  final UserEntity? user;

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => getIt<UpdateProfileCubit>(),
      child: Scaffold(
        backgroundColor: AppColors.scaffoldBackground,
        body: SafeArea(
          child: EditProfilePageBody(
            initialFullName: user?.fullName ?? '',
            initialEmail: user?.email ?? '',
          ),
        ),
      ),
    );
  }
}
