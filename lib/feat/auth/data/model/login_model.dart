import 'package:tamenny/feat/auth/data/model/auth_user_model.dart';
import 'package:tamenny/feat/auth/domain/entity/login_entity.dart';

/// Data model for [LoginEntity] with JSON serialization support.
class LoginModel extends LoginEntity {
  const LoginModel({
    required super.accessToken,
    required super.tokenType,
    required AuthUserModel super.user,
  });

  @override
  AuthUserModel get user => super.user as AuthUserModel;

  /// Creates a [LoginModel] from an API JSON map.
  factory LoginModel.fromJson(Map<String, dynamic> json) {
    return LoginModel(
      accessToken: json['accessToken'] as String,
      tokenType: json['tokenType'] as String,
      user: AuthUserModel.fromJson(json['user'] as Map<String, dynamic>),
    );
  }

  /// Converts this [LoginModel] into a JSON map.
  Map<String, dynamic> toJson() {
    return {
      'accessToken': accessToken,
      'tokenType': tokenType,
      'user': user.toJson(),
    };
  }
}
