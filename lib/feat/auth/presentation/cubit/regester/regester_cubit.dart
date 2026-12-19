import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/core/networck/dio_client.dart';
import 'package:tamenny/feat/auth/domain/usecase/regester_usecase.dart';
import 'package:tamenny/feat/auth/presentation/cubit/regester/regester_stat.dart';

/// Manages the registration flow and validation state.
class RegisterCubit extends Cubit<RegisterState> {
  final RegisterUseCase registerUseCase;

  RegisterCubit(this.registerUseCase) : super(const RegisterInitial());

  /// Validates input fields and submits the registration request.
  Future<void> register({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  }) async {
    final trimmedName = fullName.trim();
    final trimmedEmail = email.trim();

    final validationError = _validateRegisterInput(
      fullName: trimmedName,
      email: trimmedEmail,
      password: password,
      acceptTerms: acceptTerms,
    );
    if (validationError != null) {
      emit(RegisterError(validationError));
      return;
    }

    emit(const RegisterLoading());

    final result = await registerUseCase(
      fullName: trimmedName,
      email: trimmedEmail,
      password: password,
      acceptTerms: acceptTerms,
    );

    if (isClosed) return;

    result.fold(
      (failure) => emit(RegisterError(failure.message)),
      (registerEntity) {
        DioClient.setToken(registerEntity.accessToken);
        emit(RegisterSuccess(registerEntity));
      },
    );
  }

  String? _validateRegisterInput({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  }) {
    if (fullName.isEmpty || email.isEmpty || password.isEmpty) {
      return 'يرجى ملء جميع الحقول المطلوبة.';
    }

    if (!acceptTerms) {
      return 'يجب الموافقة على الشروط والأحكام للمتابعة.';
    }

    return null;
  }
}
