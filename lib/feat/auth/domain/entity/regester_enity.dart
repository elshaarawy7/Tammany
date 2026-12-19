import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';

export 'package:tamenny/feat/auth/domain/entity/user_entity.dart';

/// Domain entity representing the response of the register endpoint.
class RegisterEntity {
  final String accessToken;
  final String tokenType;
  final UserEntity user;

  const RegisterEntity({
    required this.accessToken,
    required this.tokenType,
    required this.user,
  });

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;

    return other is RegisterEntity &&
        other.accessToken == accessToken &&
        other.tokenType == tokenType &&
        other.user == user;
  }

  @override
  int get hashCode => Object.hash(accessToken, tokenType, user);
}
