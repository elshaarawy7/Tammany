import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/data/datasource/profile_datasource.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo.dart';

class ProfileRepoImpl implements ProfileRepo {
  final ProfileDatasource profileDatasource;

  ProfileRepoImpl(this.profileDatasource);

  @override
  Future<Either<Failure, UserEntity>> getProfile() async {
    final result = await profileDatasource.getProfile();
    return result.fold(
      (failure) => Left(failure),
      (userModel) => Right(userModel),
    );
  }

  @override
  Future<Either<Failure, UserEntity>> updateProfile({
    required String fullName,
    required String email,
  }) async {
    final result = await profileDatasource.updateProfile(
      fullName: fullName,
      email: email,
    );
    return result.fold(
      (failure) => Left(failure),
      (userModel) => Right(userModel),
    );
  }
}
