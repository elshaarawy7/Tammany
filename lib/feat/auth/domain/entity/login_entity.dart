import 'package:equatable/equatable.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';

export 'package:tamenny/feat/auth/domain/entity/user_entity.dart';

/// Domain entity representing the response of the login endpoint.
class LoginEntity extends Equatable {
  final String accessToken;
  final String tokenType;
  final UserEntity user;

  const LoginEntity({
    required this.accessToken,
    required this.tokenType,
    required this.user,
  });

  @override
  List<Object?> get props => [accessToken, tokenType, user];
}
