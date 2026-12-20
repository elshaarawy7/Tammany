import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_donts_card.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_emergency_banner.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_header.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_steps_card.dart';

/// Scrollable body for the First Aid Guide Details screen.
class FirstAidDetailsBody extends StatelessWidget {
  const FirstAidDetailsBody({
    super.key,
    required this.item,
    this.onEmergencyCallTap,
  });

  final FirstAidItem item;
  final VoidCallback? onEmergencyCallTap;

  @override
  Widget build(BuildContext context) {
    final steps = item.steps;
    final donts = item.donts;

    return Column(
      children: [
        FirstAidHeader(title: item.question),
        Expanded(
          child: SingleChildScrollView(
            physics: const BouncingScrollPhysics(),
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 20),
            child: Align(
              alignment: Alignment.topCenter,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 480),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (item.isEmergency) ...[
                      FirstAidEmergencyBanner(onCallTap: onEmergencyCallTap),
                      const Gap(16),
                    ],
                    if (steps.isNotEmpty) ...[
                      FirstAidStepsCard(steps: steps),
                      const Gap(16),
                    ],
                    if (donts.isNotEmpty) FirstAidDontsCard(donts: donts),
                  ],
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
