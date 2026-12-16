import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/feat/home/presentation/widgets/home_page_body.dart';

/// Root Home screen hosting the primary dashboard.
class HomePage extends StatelessWidget {
  const HomePage({super.key});

  static const String route = '/homePage';

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      backgroundColor: AppColors.scaffoldBackground,
      body: SafeArea(
        child: HomePageBody(),
      ),
    );
  }
}
