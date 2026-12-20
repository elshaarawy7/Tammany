import 'package:gap/gap.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/router/home_router.dart';
import 'package:tamenny/feat/home/presentation/widgets/home_action_card.dart';
import 'package:tamenny/feat/home/presentation/widgets/home_emergency_card.dart';
import 'package:tamenny/feat/home/presentation/widgets/home_header.dart';
import 'package:tamenny/feat/home/presentation/widgets/home_nearest_hospital_card.dart';

/// Main scrollable body of the Home tab using slivers.
class HomePageBody extends StatelessWidget {
  const HomePageBody({
    super.key,
    this.onSosTap,
    this.onDirectionsTap,
    this.onActionTap,
  });

  final VoidCallback? onSosTap;
  final VoidCallback? onDirectionsTap;
  final ValueChanged<int>? onActionTap;

  @override
  Widget build(BuildContext context) {
    final List<HomeActionItem> actionItems = [
      HomeActionItem(
        title: 'اسأل المساعد الطبي',
        icon: Icons.chat_bubble_outline_rounded,
        onTap: () {
          if (onActionTap != null) {
            onActionTap!(0);
          } else {
            context.push(HomeRouter.chatPage);
          }
        },
      ),
      HomeActionItem(
        title: 'صوّر الإصابة',
        icon: Icons.camera_alt_outlined,
        onTap: () {
          onActionTap?.call(1);
        },
      ),
      HomeActionItem(
        title: 'حلّل أشعة أو تقرير',
        icon: Icons.description_outlined,
        onTap: () {
          onActionTap?.call(2);
        },
      ),
      HomeActionItem(
        title: 'الإسعافات الأولية',
        icon: Icons.local_hospital_outlined,
        onTap: () {
          context.push(HomeRouter.firstAidPage);
        },
      ),
    ];
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 480),
        child: CustomScrollView(
          physics: const BouncingScrollPhysics(),
          slivers: [
            const SliverGap(20),
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 20),
              sliver: SliverToBoxAdapter(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const HomeHeader(),
                    const Gap(20),
                    HomeEmergencyCard(onSosTap: onSosTap),
                  ],
                ),
              ),
            ),
            const SliverGap(16),
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 20),
              sliver: SliverGrid(
                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 2,
                  crossAxisSpacing: 12,
                  mainAxisSpacing: 12,
                  childAspectRatio: 1.32,
                ),
                delegate: SliverChildBuilderDelegate(
                  (context, index) => HomeActionCard(item: actionItems[index]),
                  childCount: actionItems.length,
                ),
              ),
            ),
            const SliverGap(16),
            SliverPadding(
              padding: const EdgeInsets.symmetric(horizontal: 20),
              sliver: SliverToBoxAdapter(
                child: HomeNearestHospitalCard(
                  onDirectionsTap: onDirectionsTap,
                ),
              ),
            ),
            const SliverGap(24),
          ],
        ),
      ),
    );
  }
}
