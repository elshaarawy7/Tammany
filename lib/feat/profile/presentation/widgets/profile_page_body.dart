import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:fluttertoast/fluttertoast.dart';
import 'package:gap/gap.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/router/home_router.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/core/widgets/custom_batton.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_state.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_app_bar.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_header.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_info_card.dart';

/// Main scrollable body of the Profile screen connected to [ProfileCubit].
class ProfilePageBody extends StatelessWidget {
  const ProfilePageBody({
    super.key,
    this.onBackTap,
  });

  final VoidCallback? onBackTap;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        ProfileAppBar(onBackTap: onBackTap),
        Expanded(
          child: BlocConsumer<ProfileCubit, ProfileState>(
            listener: (context, state) {
              if (state is ProfileError) {
                Fluttertoast.showToast(
                  msg: state.message,
                  toastLength: Toast.LENGTH_LONG,
                  backgroundColor: AppColors.emergency,
                  fontSize: 16,
                  textColor: AppColors.textOnColor,
                );
              }
            },
            builder: (context, state) {
              if (state is ProfileInitial || state is ProfileLoading) {
                return const Center(
                  child: CircularProgressIndicator(color: AppColors.primary),
                );
              }

              if (state is ProfileError) {
                return _ProfileErrorView(
                  message: state.message,
                  onRetry: () => context.read<ProfileCubit>().getProfile(),
                );
              }

              if (state is ProfileSuccess) {
                final user = state.user;
                return RefreshIndicator(
                  color: AppColors.primary,
                  onRefresh: () => context.read<ProfileCubit>().getProfile(),
                  child: SingleChildScrollView(
                    physics: const AlwaysScrollableScrollPhysics(
                      parent: BouncingScrollPhysics(),
                    ),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 20,
                      vertical: 28,
                    ),
                    child: Align(
                      alignment: Alignment.topCenter,
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 480),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            ProfileHeader(
                              fullName: user.fullName,
                              email: user.email,
                            ),
                            const Gap(28),
                            ProfileInfoCard(
                              fullName: user.fullName,
                              email: user.email,
                              onEditTap: () async {
                                final updatedUser = await context
                                    .push<UserEntity>(
                                      HomeRouter.editProfilePage,
                                      extra: user,
                                    );
                                if (updatedUser != null && context.mounted) {
                                  context
                                      .read<ProfileCubit>()
                                      .setUser(updatedUser);
                                }
                              },
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                );
              }

              return const SizedBox.shrink();
            },
          ),
        ),
      ],
    );
  }
}

class _ProfileErrorView extends StatelessWidget {
  const _ProfileErrorView({
    required this.message,
    required this.onRetry,
  });

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 360),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 64,
                height: 64,
                decoration: const BoxDecoration(
                  color: AppColors.emergencyLight,
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.error_outline_rounded,
                  color: AppColors.emergency,
                  size: 32,
                ),
              ),
              const Gap(14),
              Text(
                message,
                textAlign: TextAlign.center,
                style: AppFonts.cairoMedium.copyWith(
                  color: AppColors.textPrimary,
                  fontSize: 14,
                ),
              ),
              const Gap(18),
              CustomButton(
                text: 'إعادة المحاولة',
                onPressed: onRetry,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
