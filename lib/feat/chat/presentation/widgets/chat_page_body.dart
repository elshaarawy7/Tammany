import 'package:gap/gap.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/feat/chat/presentation/widgets/chat_header.dart';
import 'package:tamenny/feat/chat/presentation/widgets/chat_input_bar.dart';
import 'package:tamenny/feat/chat/presentation/widgets/chat_message_bubble.dart';

/// Main UI/UX body of the Medical Assistant Chat screen.
class ChatBotePageBody extends StatefulWidget {
  const ChatBotePageBody({super.key, this.onBackTap});

  final VoidCallback? onBackTap;

  @override
  State<ChatBotePageBody> createState() => _ChatBotePageBodyState();
}

class _ChatBotePageBodyState extends State<ChatBotePageBody> {
  final TextEditingController _messageController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  final List<ChatMessageUiModel> _messages = [
    const ChatMessageUiModel(
      text: 'حاسس بصداع شديد وسخونية من إمبارح',
      isUser: true,
    ),
    const ChatMessageUiModel(
      text:
          'ألف سلامة عليك. الأعراض دي ممكن تكون من [الحالة المحتملة]. خد بالك من الإرشادات دي:\n'
          '١. ارتاح واشرب سوائل كتير\n'
          '٢. قيس درجة الحرارة كل كام ساعة\n'
          '٣. لو الصداع زاد أو حصل تشنج، روح الطوارئ فوراً',
      isUser: false,
    ),
  ];

  @override
  void dispose() {
    _messageController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _sendMessage() {
    final text = _messageController.text.trim();
    if (text.isEmpty) return;

    setState(() {
      _messages.add(ChatMessageUiModel(text: text, isUser: true));
      _messageController.clear();
    });

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 250),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        ChatHeader(onBackTap: widget.onBackTap),
        Expanded(
          child: Align(
            alignment: Alignment.topCenter,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: ListView.separated(
                controller: _scrollController,
                physics: const BouncingScrollPhysics(),
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 20,
                ),
                itemCount: _messages.length,
                separatorBuilder: (_, _) => const Gap(14),
                itemBuilder: (context, index) =>
                    ChatMessageBubble(message: _messages[index]),
              ),
            ),
          ),
        ),
        ChatInputBar(controller: _messageController, onSend: _sendMessage),
      ],
    );
  }
}
