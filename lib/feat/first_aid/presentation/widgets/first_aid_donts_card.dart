import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Soft-red card highlighting actions to avoid ("ماتعملش").
class FirstAidDontsCard extends StatelessWidget {
  const FirstAidDontsCard({
    super.key,
    required this.donts,
  });

  final List<String> donts;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 18),
      decoration: BoxDecoration(
        color: AppColors.emergencyLight,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.emergency),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'ماتعملش',
            style: AppFonts.cairoBold.copyWith(
              color: AppColors.emergency,
              fontSize: 15,
            ),
          ),
          const Gap(8),
          for (var i = 0; i < donts.length; i++) ...[
            if (i > 0) const Gap(6),
            Text(
              donts[i],
              style: AppFonts.cairoRegular.copyWith(
                color: AppColors.textPrimary,
                fontSize: 13.5,
                height: 1.55,
              ),
            ),
          ],
        ],
      ),
    );
  }
}
