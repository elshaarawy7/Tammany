import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/domain/entity/login_entity.dart';
import 'package:tamenny/feat/auth/domain/entity/regester_enity.dart';

abstract class AuthRepo {
  Future<Either<Failure, RegisterEntity>> register({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  });

  Future<Either<Failure, LoginEntity>> login({
    required String email,
    required String password,
  });
}