import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';

/// Data model for [UserEntity] with JSON serialization support.
class AuthUserModel extends UserEntity {
  const AuthUserModel({
    required super.userId,
    required super.fullName,
    required super.email,
    required super.createdAt,
  });

  factory AuthUserModel.fromJson(Map<String, dynamic> json) {
    return AuthUserModel(
      userId: (json['userId'] as num).toInt(),
      fullName: json['fullName'] as String,
      email: json['email'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'userId': userId,
      'fullName': fullName,
      'email': email,
      'createdAt': createdAt.toIso8601String(),
    };
  }
}
