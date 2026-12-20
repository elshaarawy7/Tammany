import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/feat/profile/domain/usecase/update_profile_usecase.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_state.dart';

/// Manages updating the current user's profile (`PATCH /api/v1/users/me`).
class UpdateProfileCubit extends Cubit<UpdateProfileState> {
  final UpdateProfileUseCase updateProfileUseCase;

  UpdateProfileCubit(this.updateProfileUseCase)
      : super(const UpdateProfileInitial());

  Future<void> updateProfile({
    required String fullName,
    required String email,
  }) async {
    final trimmedName = fullName.trim();
    final trimmedEmail = email.trim();

    if (trimmedName.isEmpty || trimmedEmail.isEmpty) {
      emit(
        const UpdateProfileError(
          'يرجى إدخال الاسم الكامل والبريد الإلكتروني.',
        ),
      );
      return;
    }

    emit(const UpdateProfileLoading());

    final result = await updateProfileUseCase(
      fullName: trimmedName,
      email: trimmedEmail,
    );

    if (isClosed) return;

    result.fold(
      (failure) => emit(UpdateProfileError(failure.message)),
      (user) => emit(UpdateProfileSuccess(user)),
    );
  }
}
