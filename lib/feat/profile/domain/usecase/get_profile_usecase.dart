import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo.dart';

/// Use case responsible for fetching the currently authenticated user profile.
class GetProfileUseCase {
  final ProfileRepo profileRepo;

  const GetProfileUseCase(this.profileRepo);

  Future<Either<Failure, UserEntity>> call() {
    return profileRepo.getProfile();
  }
}
