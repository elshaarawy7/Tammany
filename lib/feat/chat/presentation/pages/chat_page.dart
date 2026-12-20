import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/feat/chat/presentation/widgets/chat_page_body.dart';

/// Root screen for the Medical Assistant Chat feature (UI/UX).
class ChatBotPage extends StatelessWidget {
  const ChatBotPage({super.key});

  static const String route = '/chatPage';

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      backgroundColor: AppColors.scaffoldBackground,
      body: SafeArea(child: ChatBotePageBody()),
    );
  }
}
