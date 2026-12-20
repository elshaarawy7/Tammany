import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';

/// Tappable white rounded card displaying a first-aid case title and chevron.
class FirstAidCaseCard extends StatelessWidget {
  const FirstAidCaseCard({
    super.key,
    required this.item,
    this.onTap,
  });

  final FirstAidItem item;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: const BorderSide(color: AppColors.border),
      ),
      child: InkWell(
        onTap: onTap ?? () {},
        borderRadius: BorderRadius.circular(14),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  item.question,
                  style: AppFonts.cairoSemiBold.copyWith(
                    color: AppColors.textPrimary,
                    fontSize: 14.5,
                  ),
                ),
              ),
              const Gap(12),
              const Icon(
                Icons.chevron_left_rounded,
                color: AppColors.textHint,
                size: 22,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
