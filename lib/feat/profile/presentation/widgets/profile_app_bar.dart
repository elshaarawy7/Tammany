import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Top header bar for the Profile screen with back button and title.
class ProfileAppBar extends StatelessWidget {
  const ProfileAppBar({
    super.key,
    this.title = 'حسابي',
    this.onBackTap,
  });

  final String title;
  final VoidCallback? onBackTap;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      decoration: const BoxDecoration(
        color: AppColors.surface,
        border: Border(
          bottom: BorderSide(color: AppColors.divider),
        ),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
      child: Row(
        children: [
          Material(
            color: AppColors.surfaceSecondary,
            borderRadius: BorderRadius.circular(14),
            child: InkWell(
              onTap: onBackTap ?? () => Navigator.of(context).maybePop(),
              borderRadius: BorderRadius.circular(14),
              child: const SizedBox(
                width: 40,
                height: 40,
                child: Icon(
                  Icons.arrow_back_rounded,
                  size: 18,
                  color: AppColors.textPrimary,
                ),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Text(
            title,
            style: AppFonts.cairoBold.copyWith(
              color: AppColors.textPrimary,
              fontSize: 18,
            ),
          ),
        ],
      ),
    );
  }
}
