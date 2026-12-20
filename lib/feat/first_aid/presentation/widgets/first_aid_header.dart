import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Top header for First Aid screens with back button, title, and offline badge.
class FirstAidHeader extends StatelessWidget {
  const FirstAidHeader({
    super.key,
    this.title = 'الإسعافات الأولية',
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
          const Gap(12),
          Expanded(
            child: Text(
              title,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: AppFonts.cairoBold.copyWith(
                color: AppColors.textPrimary,
                fontSize: 18,
              ),
            ),
          ),
          const Gap(8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
            decoration: BoxDecoration(
              color: AppColors.primaryLight,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: AppColors.primaryBorder),
            ),
            child: Text(
              'متاح بدون إنترنت',
              style: AppFonts.cairoSemiBold.copyWith(
                color: AppColors.primaryDark,
                fontSize: 11.5,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
