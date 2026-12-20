import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/domain/usecase/get_profile_usecase.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_state.dart';

/// Manages fetching and presenting the current user profile.
class ProfileCubit extends Cubit<ProfileState> {
  final GetProfileUseCase getProfileUseCase;

  ProfileCubit(this.getProfileUseCase) : super(const ProfileInitial());

  /// Loads the logged-in user's profile from `/api/v1/auth/me`.
  Future<void> getProfile() async {
    emit(const ProfileLoading());

    final result = await getProfileUseCase();

    if (isClosed) return;

    result.fold(
      (failure) => emit(ProfileError(failure.message)),
      (user) => emit(ProfileSuccess(user)),
    );
  }

  /// Updates the displayed user immediately from an update-profile response.
  void setUser(UserEntity user) {
    emit(ProfileSuccess(user));
  }
}
