import 'package:device_preview_plus/device_preview_plus.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/router/app_router.dart';
import 'package:tamenny/core/server/getit_server.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await setupGetIt();
  runApp(const Tamenny());
}

class Tamenny extends StatelessWidget {
  const Tamenny({super.key});

  // This widget is the root of your application.
  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      debugShowCheckedModeBanner: false,
      routerConfig: AppRouter.router,
      builder: (context, child) {
        return DevicePreview.appBuilder(
          context,
          Directionality(textDirection: TextDirection.rtl, child: child!),
        );
      },
    );
  }
}
