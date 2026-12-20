import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/model/auth_user_model.dart';

abstract class ProfileDatasource {
  Future<Either<Failure, AuthUserModel>> getProfile();

  Future<Either<Failure, AuthUserModel>> updateProfile({
    required String fullName,
    required String email,
  });
}
