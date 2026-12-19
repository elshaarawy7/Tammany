import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/repo/auth_repo.dart';
import 'package:tamenny/feat/auth/domain/entity/regester_enity.dart';

/// Use case responsible for registering a new user account.
class RegisterUseCase {
  final AuthRepo authRepo;

  const RegisterUseCase(this.authRepo);

  Future<Either<Failure, RegisterEntity>> call({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  }) {
    return authRepo.register(
      fullName: fullName,
      email: email,
      password: password,
      acceptTerms: acceptTerms,
    );
  }
}
