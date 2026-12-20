import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_details_body.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_header.dart';

/// Details screen displaying step-by-step instructions and warnings for a [FirstAidItem].
class FirstAidDetailsPage extends StatelessWidget {
  const FirstAidDetailsPage({
    super.key,
    this.item,
    this.onEmergencyCallTap,
  });

  static const String routeName = '/first_aid_details';

  final FirstAidItem? item;
  final VoidCallback? onEmergencyCallTap;

  @override
  Widget build(BuildContext context) {
    final currentItem = item;
    return Scaffold(
      backgroundColor: AppColors.scaffoldBackground,
      body: SafeArea(
        child: currentItem != null
            ? FirstAidDetailsBody(
                item: currentItem,
                onEmergencyCallTap: onEmergencyCallTap,
              )
            : Column(
                children: [
                  const FirstAidHeader(),
                  Expanded(
                    child: Center(
                      child: Text(
                        'لم يتم العثور على تفاصيل الحالة',
                        style: AppFonts.cairoMedium.copyWith(
                          color: AppColors.textSecondary,
                          fontSize: 15,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
      ),
    );
  }
}
