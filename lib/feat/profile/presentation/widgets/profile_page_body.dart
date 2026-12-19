import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_app_bar.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_header.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_info_card.dart';

/// Main scrollable body of the Profile screen.
class ProfilePageBody extends StatelessWidget {
  const ProfilePageBody({
    super.key,
    this.fullName = '[الاسم الكامل]',
    this.email = 'name@email.com',
    this.phone = '01XXXXXXXXX',
    this.onBackTap,
  });

  final String fullName;
  final String email;
  final String phone;
  final VoidCallback? onBackTap;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        ProfileAppBar(onBackTap: onBackTap),
        Expanded(
          child: Align(
            alignment: Alignment.topCenter,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: SingleChildScrollView(
                physics: const BouncingScrollPhysics(),
                padding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 28,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ProfileHeader(fullName: fullName, email: email),
                    const Gap(28),
                    ProfileInfoCard(
                      fullName: fullName,
                      email: email,
                      phone: phone,
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
