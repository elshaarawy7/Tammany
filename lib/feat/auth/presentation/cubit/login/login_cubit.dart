import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/core/networck/dio_client.dart';
import 'package:tamenny/feat/auth/domain/usecase/login_uscase.dart';
import 'package:tamenny/feat/auth/presentation/cubit/login/login_state.dart';

/// Manages the login flow and validation state.
class LoginCubit extends Cubit<LoginState> {
  final LoginUseCase loginUseCase;

  LoginCubit(this.loginUseCase) : super(const LoginInitial());

  /// Validates input fields and submits the login request.
  Future<void> login({
    required String email,
    required String password,
  }) async {
    final trimmedEmail = email.trim();

    if (trimmedEmail.isEmpty || password.isEmpty) {
      emit(const LoginError('يرجى إدخال البريد الإلكتروني وكلمة المرور.'));
      return;
    }

    emit(const LoginLoading());

    final result = await loginUseCase(
      email: trimmedEmail,
      password: password,
    );

    if (isClosed) return;

    result.fold(
      (failure) => emit(LoginError(failure.message)),
      (loginEntity) {
        DioClient.setToken(loginEntity.accessToken);
        emit(LoginSuccess(loginEntity));
      },
    );
  }
}
