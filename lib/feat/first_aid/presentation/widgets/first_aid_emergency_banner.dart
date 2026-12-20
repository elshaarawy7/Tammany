import 'package:fluttertoast/fluttertoast.dart';
import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Urgent callout banner shown on emergency first-aid cases.
class FirstAidEmergencyBanner extends StatelessWidget {
  const FirstAidEmergencyBanner({
    super.key,
    this.warningText = 'حالة حرجة أو الأعراض شديدة؟ اتصل بالإسعاف فورًا',
    this.onCallTap,
  });

  final String warningText;
  final VoidCallback? onCallTap;

  void _handleCallTap() {
    if (onCallTap != null) {
      onCallTap!();
      return;
    }
    Fluttertoast.showToast(
      msg: 'جاري التحويل للاتصال بالطوارئ: 123',
      backgroundColor: AppColors.emergency,
      textColor: AppColors.textOnColor,
      fontSize: 15,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: AppColors.emergencyLight,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppColors.emergencyBorder),
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              warningText,
              style: AppFonts.cairoSemiBold.copyWith(
                color: AppColors.emergency,
                fontSize: 13,
                height: 1.4,
              ),
            ),
          ),
          const Gap(12),
          Material(
            color: AppColors.emergency,
            borderRadius: BorderRadius.circular(10),
            child: InkWell(
              onTap: _handleCallTap,
              borderRadius: BorderRadius.circular(10),
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 9,
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      Icons.phone_in_talk_rounded,
                      color: AppColors.textOnColor,
                      size: 16,
                    ),
                    const Gap(6),
                    Text(
                      'اتصل 123',
                      style: AppFonts.cairoBold.copyWith(
                        color: AppColors.textOnColor,
                        fontSize: 13,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
