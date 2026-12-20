import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Top header for the Medical Assistant Chat screen.
class ChatHeader extends StatelessWidget {
  const ChatHeader({
    super.key,
    this.onBackTap,
  });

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
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'المساعد الطبي',
                  style: AppFonts.cairoBold.copyWith(
                    color: AppColors.textPrimary,
                    fontSize: 18,
                  ),
                ),
                const Gap(2),
                Text(
                  'بيرد بالعامية المصرية • إرشادات مبدئية مش تشخيص',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: AppFonts.cairoRegular.copyWith(
                    color: AppColors.textSecondary,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
