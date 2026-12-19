import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/datasource/datasource_auth_imple.dart';
import 'package:tamenny/feat/auth/data/repo/auth_repo.dart';
import 'package:tamenny/feat/auth/domain/entity/login_entity.dart';
import 'package:tamenny/feat/auth/domain/entity/regester_enity.dart';

class AuthRepoImple implements AuthRepo {
  final DatasourceAuthImple dataSourceAuthImple;
  AuthRepoImple(this.dataSourceAuthImple);

  @override
  Future<Either<Failure, RegisterEntity>> register({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  }) async {
    final result = await dataSourceAuthImple.register(
      fullName: fullName,
      email: email,
      password: password,
      acceptTerms: acceptTerms,
    );
    return result.fold(
      (failure) => Left(failure),
      (registerModel) => Right(registerModel),
    );
  }

  @override
  Future<Either<Failure, LoginEntity>> login({
    required String email,
    required String password,
  }) async {
    final result = await dataSourceAuthImple.login(
      email: email,
      password: password,
    );
    return result.fold(
      (failure) => Left(failure),
      (loginModel) => Right(loginModel),
    );
  }
}