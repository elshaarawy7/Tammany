import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:fluttertoast/fluttertoast.dart';
import 'package:gap/gap.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/router/auth_router.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/core/utils/validators.dart';
import 'package:tamenny/core/widgets/custom_batton.dart';
import 'package:tamenny/feat/auth/presentation/cubit/login/login_cubit.dart';
import 'package:tamenny/feat/auth/presentation/cubit/login/login_state.dart';
import 'package:tamenny/feat/auth/presentation/widgets/auth_text_field.dart';

class LoginPageBody extends StatefulWidget {
  const LoginPageBody({super.key});

  @override
  State<LoginPageBody> createState() => _LoginPageBodyState();
}

class _LoginPageBodyState extends State<LoginPageBody> {
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();

  bool _isPasswordVisible = false;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.scaffoldBackground,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Align(
                      alignment: AlignmentDirectional.centerEnd,
                      child: Container(
                        width: 52,
                        height: 52,
                        decoration: BoxDecoration(
                          color: AppColors.primary,
                          borderRadius: BorderRadius.circular(14),
                        ),
                        child: const Icon(
                          Icons.health_and_safety_outlined,
                          color: AppColors.textOnColor,
                          size: 30,
                        ),
                      ),
                    ),
                    const Gap(20),
                    Text(
                      'أهلاً بيك تاني',
                      style: AppFonts.cairoBold.copyWith(
                        color: AppColors.textPrimary,
                        fontSize: 26,
                      ),
                    ),
                    const Gap(4),
                    Text(
                      'سجل دخولك عشان تكمل',
                      style: AppFonts.cairoRegular.copyWith(
                        color: AppColors.textSecondary,
                        fontSize: 15,
                      ),
                    ),
                    const Gap(28),
                    AuthTextField(
                      controller: _emailController,
                      label: 'البريد الإلكتروني',
                      hintText: 'name@email.com',
                      keyboardType: TextInputType.emailAddress,
                      textDirection: TextDirection.ltr,
                      validator: AppValidators.email,
                    ),
                    const Gap(18),
                    AuthTextField(
                      controller: _passwordController,
                      label: 'كلمة السر',
                      hintText: 'أدخل كلمة السر',
                      obscureText: !_isPasswordVisible,
                      suffixIcon: Icon(
                        _isPasswordVisible
                            ? Icons.visibility_off_outlined
                            : Icons.visibility_outlined,
                        color: AppColors.textSecondary,
                      ),
                      onSuffixTap: () {
                        setState(() {
                          _isPasswordVisible = !_isPasswordVisible;
                        });
                      },
                      validator: AppValidators.password
                    ),
                    const Gap(8),
                    Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: Text(
                        'نسيت كلمة السر؟',
                        style: AppFonts.cairoSemiBold.copyWith(
                          color: AppColors.primary,
                          fontSize: 13,
                        ),
                      ),
                    ),
                    const Gap(12),
                    BlocConsumer<LoginCubit, LoginState>(
                      listener: (context, state) {
                        if (state is LoginSuccess) {
                          Fluttertoast.showToast(
                            msg: 'تم تسجيل الدخول بنجاح',
                            backgroundColor: AppColors.onlineStatus,
                            fontSize: 16,
                            textColor: AppColors.textOnColor,
                          );
                          context.go(AuthRouter.homePage);
                        } else if (state is LoginError) {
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
                        if (state is LoginLoading) {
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
                          text: 'تسجيل الدخول',
                          onPressed: () {
                            if (_formKey.currentState?.validate() ?? false) {
                              context.read<LoginCubit>().login(
                                email: _emailController.text,
                                password: _passwordController.text,
                              );
                            }
                          },
                        );
                      },
                    ),
                    const Gap(20),
                    Container(
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: AppColors.emergencyLight,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppColors.emergencyBorder),
                      ),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.health_and_safety_outlined,
                            color: AppColors.emergency,
                          ),
                          const Gap(12),
                          Expanded(
                            child: Text(
                              'محتاج مساعدة طبية؟ تواصل مع الطوارئ فورًا.',
                              style: AppFonts.cairoMedium.copyWith(
                                color: AppColors.textPrimary,
                                fontSize: 13,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ), 

                    Gap(20), 

                    Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          "ليس لديك حساب؟",
                          style: AppFonts.cairoRegular.copyWith(
                            color: AppColors.textSecondary,
                            fontSize: 13,
                          ),
                        ),
                        const Gap(4),
                        GestureDetector(
                          onTap: () {
                            context.push(AuthRouter.register);
                          },
                          child: Text(
                            'إنشاء حساب',
                            style: AppFonts.cairoSemiBold.copyWith(
                              color: AppColors.primary,
                              fontSize: 13,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
