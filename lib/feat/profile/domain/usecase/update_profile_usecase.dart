import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo.dart';

/// Use case responsible for updating the currently authenticated user's profile.
class UpdateProfileUseCase {
  final ProfileRepo profileRepo;

  const UpdateProfileUseCase(this.profileRepo);

  Future<Either<Failure, UserEntity>> call({
    required String fullName,
    required String email,
  }) {
    return profileRepo.updateProfile(
      fullName: fullName,
      email: email,
    );
  }
}
