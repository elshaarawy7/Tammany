// core/utils/validators.dart

abstract class AppValidators {
  AppValidators._();

  // =========================
  // General Validators
  // =========================

  /// Checks if the value is empty.
  static String? required(
    String? value, {
    String fieldName = 'هذا الحقل',
  }) {
    if (value == null || value.trim().isEmpty) {
      return '$fieldName مطلوب';
    }

    return null;
  }

  /// Validates email format.
  static String? email(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'من فضلك أدخل البريد الإلكتروني';
    }

    final email = value.trim();

    final emailRegex = RegExp(
      r'^[\w\.\-]+@([\w\-]+\.)+[\w\-]{2,}$',
    );

    if (!emailRegex.hasMatch(email)) {
      return 'من فضلك أدخل بريد إلكتروني صحيح';
    }

    return null;
  }

  /// Validates password.
  static String? password(String? value) {
    if (value == null || value.isEmpty) {
      return 'من فضلك أدخل كلمة السر';
    }

    if (value.length < 8) {
      return 'كلمة السر يجب أن تكون 8 أحرف على الأقل';
    }

    return null;
  }

  /// Validates password confirmation.
  static String? confirmPassword(
    String? value,
    String password,
  ) {
    if (value == null || value.isEmpty) {
      return 'من فضلك أكد كلمة السر';
    }

    if (value != password) {
      return 'كلمتا المرور غير متطابقتين';
    }

    return null;
  }

  /// Validates username/name.
  static String? name(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'من فضلك أدخل الاسم الكامل';
    }

    final trimmed = value.trim();

    if (trimmed.length < 2) {
      return 'الاسم يجب أن يكون حرفين على الأقل';
    }

    final nameRegex = RegExp(r'^[\u0600-\u06FFa-zA-Z\s.\-]+$');
    if (!nameRegex.hasMatch(trimmed)) {
      return 'من فضلك أدخل اسماً صحيحاً يحتوي على حروف فقط';
    }

    return null;
  }

  /// Validates phone number.
  static String? phone(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'من فضلك أدخل رقم الهاتف';
    }

    final phone = value.trim();

    final phoneRegex = RegExp(
      r'^\+?[0-9]{10,15}$',
    );

    if (!phoneRegex.hasMatch(phone)) {
      return 'من فضلك أدخل رقم هاتف صحيح';
    }

    return null;
  }

  // =========================
  // Auth Validators
  // =========================

  /// Login validation.
  ///
  /// Returns an error message if email or password is invalid.
  static String? login({
    required String? email,
    required String? password,
  }) {
    final emailError = AppValidators.email(email);

    if (emailError != null) {
      return emailError;
    }

    final passwordError = AppValidators.password(password);

    if (passwordError != null) {
      return passwordError;
    }

    return null;
  }

  /// Register validation.
  ///
  /// Validates name, email, password and confirm password.
  static String? register({
    required String? name,
    required String? email,
    required String? password,
    required String? confirmPasswordValue,
  }) {
    final nameError = AppValidators.name(name);

    if (nameError != null) {
      return nameError;
    }

    final emailError = AppValidators.email(email);

    if (emailError != null) {
      return emailError;
    }

    final passwordError = AppValidators.password(password);

    if (passwordError != null) {
      return passwordError;
    }

    final confirmPasswordError = AppValidators.confirmPassword(
      confirmPasswordValue,
      password ?? '',
    );

    if (confirmPasswordError != null) {
      return confirmPasswordError;
    }

    return null;
  }

  /// Forgot password validation.
  static String? forgotPassword(String? email) {
    return AppValidators.email(email);
  }
}
