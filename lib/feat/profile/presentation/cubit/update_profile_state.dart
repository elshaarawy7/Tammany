import 'package:equatable/equatable.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';

abstract class UpdateProfileState extends Equatable {
  const UpdateProfileState();

  @override
  List<Object?> get props => [];
}

class UpdateProfileInitial extends UpdateProfileState {
  const UpdateProfileInitial();
}

class UpdateProfileLoading extends UpdateProfileState {
  const UpdateProfileLoading();
}

class UpdateProfileSuccess extends UpdateProfileState {
  final UserEntity user;

  const UpdateProfileSuccess(this.user);

  @override
  List<Object?> get props => [user];
}

class UpdateProfileError extends UpdateProfileState {
  final String message;

  const UpdateProfileError(this.message);

  @override
  List<Object?> get props => [message];
}
