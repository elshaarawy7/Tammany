import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_page_body.dart';

/// Root Profile screen displaying user account details.
class ProfilePage extends StatelessWidget {
  const ProfilePage({
    super.key,
    this.fullName = 'الاسم الكامل',
    this.email = 'name@email.com',
    this.phone = '01XXXXXXXXX',
    this.onBackTap,
  });

  static const String route = '/profilePage';

  final String fullName;
  final String email;
  final String phone;
  final VoidCallback? onBackTap;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.scaffoldBackground,
      body: SafeArea(
        child: ProfilePageBody(
          fullName: fullName,
          email: email,
          phone: phone,
          onBackTap: onBackTap,
        ),
      ),
    );
  }
}
