import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Top greeting header displayed on the home screen.
class HomeHeader extends StatelessWidget {
  const HomeHeader({
    super.key,
    this.title = 'أهلاً بيك',
    this.subtitle = 'محتاج مساعدة إيه دلوقتي؟',
  });

  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: AppFonts.cairoBold.copyWith(
            color: AppColors.textPrimary,
            fontSize: 24,
            height: 1.25,
          ),
        ),
        const Gap(4),
        Text(
          subtitle,
          style: AppFonts.cairoRegular.copyWith(
            color: AppColors.textSecondary,
            fontSize: 14,
          ),
        ),
      ],
    );
  }
}
