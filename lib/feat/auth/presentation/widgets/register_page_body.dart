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
import 'package:tamenny/feat/auth/presentation/cubit/regester/regester_cubit.dart';
import 'package:tamenny/feat/auth/presentation/cubit/regester/regester_stat.dart';
import 'package:tamenny/feat/auth/presentation/widgets/auth_text_field.dart';

class RegisterPageBody extends StatefulWidget {
  const RegisterPageBody({super.key});

  @override
  State<RegisterPageBody> createState() => _RegisterPageBodyState();
}

class _RegisterPageBodyState extends State<RegisterPageBody> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();

  bool _isPasswordVisible = false;
  bool _acceptTerms = false;

  @override
  void dispose() {
    _nameController.dispose();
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
                      'إنشاء حساب جديد',
                      style: AppFonts.cairoBold.copyWith(
                        color: AppColors.textPrimary,
                        fontSize: 26,
                      ),
                    ),
                    const Gap(4),
                    Text(
                      'سجل بياناتك عشان تبدأ',
                      style: AppFonts.cairoRegular.copyWith(
                        color: AppColors.textSecondary,
                        fontSize: 15,
                      ),
                    ),
                    const Gap(28),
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
                      validator: AppValidators.password,
                    ),
                    const Gap(12),
                    Row(
                      children: [
                        Checkbox(
                          value: _acceptTerms,
                          activeColor: AppColors.primary,
                          onChanged: (value) {
                            setState(() {
                              _acceptTerms = value ?? false;
                            });
                          },
                        ),
                        Expanded(
                          child: GestureDetector(
                            onTap: () {
                              setState(() {
                                _acceptTerms = !_acceptTerms;
                              });
                            },
                            child: Text(
                              'أوافق على الشروط والأحكام',
                              style: AppFonts.cairoRegular.copyWith(
                                color: AppColors.textSecondary,
                                fontSize: 13,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                    const Gap(20),
                    BlocConsumer<RegisterCubit, RegisterState>(
                      listener: (context, state) {
                        if (state is RegisterSuccess) {
                          Fluttertoast.showToast(
                            msg: 'تم إنشاء الحساب بنجاح',
                            backgroundColor: AppColors.onlineStatus,
                            fontSize: 16,
                            textColor: AppColors.textOnColor,
                          );
                          context.go(AuthRouter.homePage);
                        } else if (state is RegisterError) {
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
                        if (state is RegisterLoading) {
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
                          text: 'إنشاء حساب',
                          onPressed: () {
                            if (_formKey.currentState?.validate() ?? false) {
                              context.read<RegisterCubit>().register(
                                fullName: _nameController.text,
                                email: _emailController.text,
                                password: _passwordController.text,
                                acceptTerms: _acceptTerms,
                              );
                            }
                          },
                        );
                      },
                    ),
                    const Gap(12),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          'لديك حساب بالفعل؟',
                          style: AppFonts.cairoRegular.copyWith(
                            color: AppColors.textSecondary,
                            fontSize: 13,
                          ),
                        ),
                        const Gap(4),
                        GestureDetector(
                          onTap: () {
                            Navigator.pop(context);
                          },
                          child: Text(
                            'تسجيل الدخول',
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
