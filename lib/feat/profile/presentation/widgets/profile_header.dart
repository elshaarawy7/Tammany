import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Centered avatar, full name, and email header for the Profile screen.
class ProfileHeader extends StatelessWidget {
  const ProfileHeader({
    super.key,
    this.fullName = '[الاسم الكامل]',
    this.email = 'name@email.com',
  });

  final String fullName;
  final String email;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 96,
          height: 96,
          decoration: const BoxDecoration(
            color: AppColors.primaryLight,
            shape: BoxShape.circle,
          ),
          clipBehavior: Clip.antiAlias,
          child: const Align(
            alignment: Alignment.bottomCenter,
            child: Icon(
              Icons.person_rounded,
              size: 76,
              color: AppColors.primaryDark,
            ),
          ),
        ),
        const Gap(16),
        Text(
          fullName,
          textAlign: TextAlign.center,
          style: AppFonts.cairoBold.copyWith(
            color: AppColors.textPrimary,
            fontSize: 20,
          ),
        ),
        const Gap(4),
        Text(
          email,
          textDirection: TextDirection.ltr,
          textAlign: TextAlign.center,
          style: AppFonts.cairoRegular.copyWith(
            color: AppColors.textSecondary,
            fontSize: 13.5,
          ),
        ),
      ],
    );
  }
}
