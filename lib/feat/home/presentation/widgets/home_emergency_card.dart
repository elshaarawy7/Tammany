import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// High-emphasis emergency SOS banner card.
class HomeEmergencyCard extends StatelessWidget {
  const HomeEmergencyCard({
    super.key,
    this.onSosTap,
  });

  final VoidCallback? onSosTap;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: AppColors.emergency,
        borderRadius: BorderRadius.circular(18),
        boxShadow: [
          BoxShadow(
            color: AppColors.emergency.withValues(alpha: 0.22),
            blurRadius: 16,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'حالة طوارئ؟',
            style: AppFonts.cairoBold.copyWith(
              color: AppColors.textOnColor,
              fontSize: 18,
            ),
          ),
          const Gap(4),
          Text(
            'هنبعت موقعك وبياناتك الطبية لجهة الطوارئ',
            style: AppFonts.cairoRegular.copyWith(
              color: AppColors.textOnColor.withValues(alpha: 0.9),
              fontSize: 12.5,
            ),
          ),
          const Gap(14),
          Material(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(12),
            child: InkWell(
              onTap: onSosTap ?? () {},
              borderRadius: BorderRadius.circular(12),
              child: SizedBox(
                height: 46,
                child: Center(
                  child: Text(
                    'SOS • اتصل بالإسعاف 123',
                    style: AppFonts.cairoBold.copyWith(
                      color: AppColors.emergency,
                      fontSize: 15,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
