import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/repo/auth_repo.dart';
import 'package:tamenny/feat/auth/domain/entity/login_entity.dart';

/// Use case responsible for logging in an existing user.
class LoginUseCase {
  final AuthRepo authRepo;

  const LoginUseCase(this.authRepo);

  Future<Either<Failure, LoginEntity>> call({
    required String email,
    required String password,
  }) {
    return authRepo.login(
      email: email,
      password: password,
    );
  }
}
