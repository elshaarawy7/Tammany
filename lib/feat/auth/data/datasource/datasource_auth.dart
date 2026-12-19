import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/model/login_model.dart';
import 'package:tamenny/feat/auth/data/model/regester_model.dart';

abstract class DatasourceAuth {
  Future<Either<Failure, RegisterModel>> register({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  });

  Future<Either<Failure, LoginModel>> login({
    required String email,
    required String password,
  });
}