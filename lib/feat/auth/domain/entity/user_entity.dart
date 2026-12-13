/// Represents the authenticated user profile returned by auth endpoints.
class UserEntity {
  final int userId;
  final String fullName;
  final String email;
  final DateTime createdAt;

  const UserEntity({
    required this.userId,
    required this.fullName,
    required this.email,
    required this.createdAt,
  });

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;

    return other is UserEntity &&
        other.userId == userId &&
        other.fullName == fullName &&
        other.email == email &&
        other.createdAt == createdAt;
  }

  @override
  int get hashCode => Object.hash(userId, fullName, email, createdAt);
}
