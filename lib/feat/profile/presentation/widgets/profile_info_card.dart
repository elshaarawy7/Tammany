import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Card displaying account information rows (name, email) and an edit button.
class ProfileInfoCard extends StatelessWidget {
  const ProfileInfoCard({
    super.key,
    required this.fullName,
    required this.email,
    this.onEditTap,
  });

  final String fullName;
  final String email;
  final VoidCallback? onEditTap;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(18),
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
            'بيانات الحساب',
            style: AppFonts.cairoBold.copyWith(
              color: AppColors.textPrimary,
              fontSize: 15,
            ),
          ),
          const Gap(8),
          _ProfileInfoRow(label: 'الاسم', value: fullName),
          const Divider(color: AppColors.divider, height: 1),
          _ProfileInfoRow(
            label: 'البريد الإلكتروني',
            value: email,
            isLtrValue: true,
          ),
          if (onEditTap != null) ...[
            const Divider(color: AppColors.divider, height: 1),
            const Gap(16),
            SizedBox(
              width: double.infinity,
              height: 46,
              child: Material(
                color: AppColors.primaryLight,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                  side: const BorderSide(color: AppColors.primaryBorder),
                ),
                child: InkWell(
                  onTap: onEditTap,
                  borderRadius: BorderRadius.circular(12),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(
                        Icons.edit_outlined,
                        color: AppColors.primary,
                        size: 18,
                      ),
                      const Gap(8),
                      Text(
                        'تحديث البيانات',
                        style: AppFonts.cairoBold.copyWith(
                          color: AppColors.primary,
                          fontSize: 14,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _ProfileInfoRow extends StatelessWidget {
  const _ProfileInfoRow({
    required this.label,
    required this.value,
    this.isLtrValue = false,
  });

  final String label;
  final String value;
  final bool isLtrValue;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 14),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: AppFonts.cairoRegular.copyWith(
              color: AppColors.textSecondary,
              fontSize: 14,
            ),
          ),
          const Gap(12),
          Flexible(
            child: Text(
              value,
              textDirection: isLtrValue ? TextDirection.ltr : null,
              overflow: TextOverflow.ellipsis,
              maxLines: 1,
              textAlign: TextAlign.end,
              style: AppFonts.cairoMedium.copyWith(
                color: AppColors.textPrimary,
                fontSize: 14,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
