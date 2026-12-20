import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:fluttertoast/fluttertoast.dart';
import 'package:gap/gap.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/core/utils/validators.dart';
import 'package:tamenny/core/widgets/custom_batton.dart';
import 'package:tamenny/feat/auth/presentation/widgets/auth_text_field.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_state.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_app_bar.dart';

/// Form body for editing the user's profile details (full name & email).
class EditProfilePageBody extends StatefulWidget {
  const EditProfilePageBody({
    super.key,
    this.initialFullName = '',
    this.initialEmail = '',
  });

  final String initialFullName;
  final String initialEmail;

  @override
  State<EditProfilePageBody> createState() => _EditProfilePageBodyState();
}

class _EditProfilePageBodyState extends State<EditProfilePageBody> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _nameController;
  late final TextEditingController _emailController;

  @override
  void initState() {
    super.initState();
    _nameController = TextEditingController(text: widget.initialFullName);
    _emailController = TextEditingController(text: widget.initialEmail);
  }

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    super.dispose();
  }

  void _handleSave() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    context.read<UpdateProfileCubit>().updateProfile(
      fullName: _nameController.text,
      email: _emailController.text,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const ProfileAppBar(title: 'تحديث البيانات'),
        Expanded(
          child: SingleChildScrollView(
            physics: const BouncingScrollPhysics(),
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 28),
            child: Align(
              alignment: Alignment.topCenter,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 480),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Center(
                        child: Container(
                          width: 96,
                          height: 96,
                          decoration: const BoxDecoration(
                            color: AppColors.primaryLight,
                            shape: BoxShape.circle,
                          ),
                          clipBehavior: Clip.antiAlias,
                          child: const Align(
                            alignment: Alignment.bottomCenter,
                            child: Icon(
                              Icons.person_rounded,
                              size: 76,
                              color: AppColors.primaryDark,
                            ),
                          ),
                        ),
                      ),
                      const Gap(28),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 20,
                          vertical: 22,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.surface,
                          borderRadius: BorderRadius.circular(18),
                          border: Border.all(color: AppColors.border),
                          boxShadow: [
                            BoxShadow(
                              color: AppColors.textPrimary.withValues(
                                alpha: 0.04,
                              ),
                              blurRadius: 10,
                              offset: const Offset(0, 3),
                            ),
                          ],
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Text(
                              'تعديل بيانات الحساب',
                              style: AppFonts.cairoBold.copyWith(
                                color: AppColors.textPrimary,
                                fontSize: 15,
                              ),
                            ),
                            const Gap(18),
                            AuthTextField(
                              controller: _nameController,
                              label: 'الاسم الكامل',
                              hintText: 'أدخل اسمك الكامل',
                              validator: AppValidators.name,
                            ),
                            const Gap(18),
                            AuthTextField(
                              controller: _emailController,
                              label: 'البريد الإلكتروني',
                              hintText: 'name@email.com',
                              keyboardType: TextInputType.emailAddress,
                              textDirection: TextDirection.ltr,
                              validator: AppValidators.email,
                            ),
                            const Gap(24),
                            BlocConsumer<UpdateProfileCubit, UpdateProfileState>(
                              listener: (context, state) {
                                if (state is UpdateProfileSuccess) {
                                  Fluttertoast.showToast(
                                    msg: 'تم تحديث البيانات بنجاح',
                                    backgroundColor: AppColors.onlineStatus,
                                    fontSize: 16,
                                    textColor: AppColors.textOnColor,
                                  );
                                  context.pop(state.user);
                                } else if (state is UpdateProfileError) {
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
                                if (state is UpdateProfileLoading) {
                                  return Container(
                                    width: double.infinity,
                                    height: 50,
                                    decoration: BoxDecoration(
                                      color: AppColors.primary,
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: const Center(
                                      child: SizedBox(
                                        width: 24,
                                        height: 24,
                                        child: CircularProgressIndicator(
                                          color: AppColors.textOnColor,
                                          strokeWidth: 2.5,
                                        ),
                                      ),
                                    ),
                                  );
                                }

                                return CustomButton(
                                  text: 'حفظ التعديلات',
                                  onPressed: _handleSave,
                                );
                              },
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
