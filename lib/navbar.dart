import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/server/getit_server.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';
import 'package:tamenny/feat/home/presentation/widgets/home_page_body.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_page_body.dart';

/// Main navigation shell with an animated bottom nav bar (Home & Profile).
class AppNavBar extends StatefulWidget {
  const AppNavBar({
    super.key,
    this.initialIndex = 0,
    this.homeBody,
    this.profileBody,
  });  

  static const String route = "/NavBarPage";

  final int initialIndex;
  final Widget? homeBody;
  final Widget? profileBody;

  @override
  State<AppNavBar> createState() => _AppNavBarState();
}

class _AppNavBarState extends State<AppNavBar> {
  late int _currentIndex;

  @override
  void initState() {
    super.initState();
    _currentIndex = widget.initialIndex.clamp(0, 1);
  }

  void _onTabSelected(int index) {
    if (index == _currentIndex) return;
    setState(() {
      _currentIndex = index;
    });
  }

  @override
  Widget build(BuildContext context) {
    final isRtl = Directionality.of(context) == TextDirection.rtl;
    final pages = [
      widget.homeBody ?? const SafeArea(child: HomePageBody()),
      widget.profileBody ??
          BlocProvider(
            create: (_) => getIt<ProfileCubit>()..getProfile(),
            child: SafeArea(
              child: ProfilePageBody(
                onBackTap: () => _onTabSelected(0),
              ),
            ),
          ),
    ];

    return Scaffold(
      backgroundColor: AppColors.scaffoldBackground,
      body: AnimatedSwitcher(
        duration: const Duration(milliseconds: 280),
        switchInCurve: Curves.easeOutCubic,
        switchOutCurve: Curves.easeInCubic,
        transitionBuilder: (child, animation) {
          final isIncoming = child.key == ValueKey(_currentIndex);
          final direction = _currentIndex == 1 ? 1.0 : -1.0;
          final xOffset = (isRtl ? -direction : direction) * 0.06;
          final beginOffset = Offset(isIncoming ? xOffset : -xOffset, 0);

          return FadeTransition(
            opacity: animation,
            child: SlideTransition(
              position: Tween<Offset>(
                begin: beginOffset,
                end: Offset.zero,
              ).animate(animation),
              child: child,
            ),
          );
        },
        child: KeyedSubtree(
          key: ValueKey(_currentIndex),
          child: pages[_currentIndex],
        ),
      ),
      bottomNavigationBar: CustomBottomNavBar(
        currentIndex: _currentIndex,
        onTap: _onTabSelected,
      ),
    );
  }
}

/// Reusable animated bottom navigation bar containing Home and Profile tabs.
class CustomBottomNavBar extends StatelessWidget {
  const CustomBottomNavBar({
    super.key,
    required this.currentIndex,
    required this.onTap,
  });

  final int currentIndex;
  final ValueChanged<int> onTap;

  static const _duration = Duration(milliseconds: 280);
  static const _curve = Curves.easeOutCubic;

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
        child: Container(
          height: 66,
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: AppColors.border),
            boxShadow: [
              BoxShadow(
                color: AppColors.textPrimary.withValues(alpha: 0.06),
                blurRadius: 16,
                offset: const Offset(0, 4),
              ),
            ],
          ),
          child: Stack(
            children: [
              AnimatedAlign(
                duration: _duration,
                curve: _curve,
                alignment: currentIndex == 0
                    ? AlignmentDirectional.centerStart
                    : AlignmentDirectional.centerEnd,
                child: FractionallySizedBox(
                  widthFactor: 0.5,
                  heightFactor: 1,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: AppColors.primaryLight,
                      borderRadius: BorderRadius.circular(18),
                    ),
                  ),
                ),
              ),
              Row(
                children: [
                  Expanded(
                    child: _NavBarItem(
                      label: 'الرئيسية',
                      icon: Icons.home_outlined,
                      activeIcon: Icons.home_rounded,
                      isSelected: currentIndex == 0,
                      onTap: () => onTap(0),
                    ),
                  ),
                  Expanded(
                    child: _NavBarItem(
                      label: 'حسابي',
                      icon: Icons.person_outline_rounded,
                      activeIcon: Icons.person_rounded,
                      isSelected: currentIndex == 1,
                      onTap: () => onTap(1),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _NavBarItem extends StatelessWidget {
  const _NavBarItem({
    required this.label,
    required this.icon,
    required this.activeIcon,
    required this.isSelected,
    required this.onTap,
  });

  final String label;
  final IconData icon;
  final IconData activeIcon;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = isSelected ? AppColors.primary : AppColors.textSecondary;

    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: onTap,
      child: Center(
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            AnimatedScale(
              duration: CustomBottomNavBar._duration,
              curve: CustomBottomNavBar._curve,
              scale: isSelected ? 1.12 : 1.0,
              child: AnimatedSwitcher(
                duration: const Duration(milliseconds: 200),
                child: Icon(
                  isSelected ? activeIcon : icon,
                  key: ValueKey(isSelected),
                  color: color,
                  size: 24,
                ),
              ),
            ),
            const SizedBox(width: 8),
            AnimatedDefaultTextStyle(
              duration: CustomBottomNavBar._duration,
              curve: CustomBottomNavBar._curve,
              style: (isSelected ? AppFonts.cairoSemiBold : AppFonts.cairoMedium)
                  .copyWith(color: color, fontSize: 14),
              child: Text(label),
            ),
          ],
        ),
      ),
    );
  }
}
