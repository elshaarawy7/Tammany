import 'package:tamenny/feat/auth/data/model/auth_user_model.dart';
import 'package:tamenny/feat/auth/domain/entity/regester_enity.dart';

/// Data model for [RegisterEntity] with JSON serialization support.
class RegisterModel extends RegisterEntity {
  const RegisterModel({
    required super.accessToken,
    required super.tokenType,
    required AuthUserModel super.user,
  });

  @override
  AuthUserModel get user => super.user as AuthUserModel;

  factory RegisterModel.fromJson(Map<String, dynamic> json) {
    return RegisterModel(
      accessToken: json['accessToken'] as String,
      tokenType: json['tokenType'] as String,
      user: AuthUserModel.fromJson(json['user'] as Map<String, dynamic>),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'accessToken': accessToken,
      'tokenType': tokenType,
      'user': user.toJson(),
    };
  }
}
