import 'package:device_preview_plus/device_preview_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/router/auth_router.dart';
import 'package:tamenny/core/server/getit_server.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await setupGetIt();
  runApp(
    DevicePreview(
      enabled: !kReleaseMode,
      builder: (context) => const Tamenny(),
    ),
  );
}

class Tamenny extends StatelessWidget {
  const Tamenny({super.key});

  // This widget is the root of your application.
  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      debugShowCheckedModeBanner: false,
      locale: DevicePreview.locale(context),
      routerConfig: AuthRouter.router,
      builder: (context, child) {
        return DevicePreview.appBuilder(
          context,
          Directionality(
            textDirection: TextDirection.rtl,
            child: child!,
          ),
        );
      },
    );
  }
}
