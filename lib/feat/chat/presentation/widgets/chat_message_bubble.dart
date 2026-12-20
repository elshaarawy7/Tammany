import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/core/theme/app_fonts.dart';

/// Simple UI model representing a chat message bubble.
class ChatMessageUiModel {
  const ChatMessageUiModel({
    required this.text,
    required this.isUser,
  });

  final String text;
  final bool isUser;
}

/// Renders either a user message bubble (teal, start-aligned) or an assistant
/// message bubble (white, end-aligned).
class ChatMessageBubble extends StatelessWidget {
  const ChatMessageBubble({
    super.key,
    required this.message,
  });

  final ChatMessageUiModel message;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;

    return Align(
      alignment: isUser
          ? AlignmentDirectional.centerStart
          : AlignmentDirectional.centerEnd,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: MediaQuery.sizeOf(context).width * 0.78,
        ),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(
            color: isUser ? AppColors.primary : AppColors.surface,
            borderRadius: BorderRadiusDirectional.only(
              topStart: const Radius.circular(18),
              topEnd: const Radius.circular(18),
              bottomStart: Radius.circular(isUser ? 4 : 18),
              bottomEnd: Radius.circular(isUser ? 18 : 4),
            ),
            border: isUser ? null : Border.all(color: AppColors.border),
            boxShadow: isUser
                ? null
                : [
                    BoxShadow(
                      color: AppColors.textPrimary.withValues(alpha: 0.04),
                      blurRadius: 8,
                      offset: const Offset(0, 2),
                    ),
                  ],
          ),
          child: Text(
            message.text,
            style: AppFonts.cairoRegular.copyWith(
              color: isUser ? AppColors.textOnColor : AppColors.textPrimary,
              fontSize: 14,
              height: 1.55,
            ),
          ),
        ),
      ),
    );
  }
}
