import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/core/utils/validators.dart';
import 'package:tamenny/core/widgets/custom_batton.dart';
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
  final TextEditingController _confirmPasswordController =
      TextEditingController();
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();

  bool _isPasswordVisible = false;
  bool _isConfirmPasswordVisible = false;

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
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
                      validator: AppValidators.password
                    ),
                    const Gap(18),
                    AuthTextField(
                      controller: _confirmPasswordController,
                      label: 'تأكيد كلمة السر',
                      hintText: 'أعد إدخال كلمة السر',
                      obscureText: !_isConfirmPasswordVisible,
                      suffixIcon: Icon(
                        _isConfirmPasswordVisible
                            ? Icons.visibility_off_outlined
                            : Icons.visibility_outlined,
                        color: AppColors.textSecondary,
                      ),
                      onSuffixTap: () {
                        setState(() {
                          _isConfirmPasswordVisible =
                              !_isConfirmPasswordVisible;
                        });
                      },
                      validator: (value) => AppValidators.confirmPassword(
                        value,
                        _passwordController.text,
                      ),
                    ),
                    const Gap(24),
                    CustomButton(
                      text: 'إنشاء حساب',
                      onPressed: () => _formKey.currentState?.validate(),
                    ), 

                    Gap(12), 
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
