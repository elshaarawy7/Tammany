import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// White rounded card displaying numbered step-by-step first-aid instructions.
class FirstAidStepsCard extends StatelessWidget {
  const FirstAidStepsCard({
    super.key,
    required this.steps,
  });

  final List<String> steps;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 20),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
        boxShadow: [
          BoxShadow(
            color: AppColors.textPrimary.withValues(alpha: 0.04),
            blurRadius: 10,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'اعمل إيه خطوة بخطوة',
            style: AppFonts.cairoBold.copyWith(
              color: AppColors.textPrimary,
              fontSize: 16,
            ),
          ),
          const Gap(16),
          for (var i = 0; i < steps.length; i++) ...[
            if (i > 0) const Gap(14),
            _FirstAidStepRow(
              stepNumber: i + 1,
              text: steps[i],
            ),
          ],
        ],
      ),
    );
  }
}

class _FirstAidStepRow extends StatelessWidget {
  const _FirstAidStepRow({
    required this.stepNumber,
    required this.text,
  });

  final int stepNumber;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 28,
          height: 28,
          decoration: const BoxDecoration(
            color: AppColors.primaryDark,
            shape: BoxShape.circle,
          ),
          alignment: Alignment.center,
          child: Text(
            '$stepNumber',
            style: AppFonts.cairoBold.copyWith(
              color: AppColors.textOnColor,
              fontSize: 13,
            ),
          ),
        ),
        const Gap(12),
        Expanded(
          child: Padding(
            padding: const EdgeInsets.only(top: 2),
            child: Text(
              text,
              style: AppFonts.cairoRegular.copyWith(
                color: AppColors.textPrimary,
                fontSize: 14,
                height: 1.55,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
