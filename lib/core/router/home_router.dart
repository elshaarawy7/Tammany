import 'package:go_router/go_router.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/chat/presentation/pages/chat_page.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/presentation/pages/first_aid_details_page.dart';
import 'package:tamenny/feat/first_aid/presentation/pages/first_aid_page.dart';
import 'package:tamenny/feat/profile/presentation/pages/edit_profile_page.dart';
import 'package:tamenny/navbar.dart';

abstract class HomeRouter {
  static const String firstAidPage = '/FirstAidPage';
  static const String firstAidDetailsPage = '/FirstAidDetailsPage';
  static const String navBarPage = '/navBarPage';
  static const String editProfilePage = '/editProfilePage';
  static const String chatPage = '/chatPage';

  static final List<RouteBase> routes = [
    GoRoute(path: chatPage, builder: (context, state) => const ChatBotPage()),
    GoRoute(
      path: firstAidPage,
      builder: (context, state) => const FirstAidPage(),
    ),
    GoRoute(
      path: firstAidDetailsPage,
      builder: (context, state) =>
          FirstAidDetailsPage(item: state.extra as FirstAidItem?),
    ),
    GoRoute(
      path: navBarPage,
      builder: (context, state) => const AppNavBar(initialIndex: 0),
    ),
    GoRoute(
      path: editProfilePage,
      builder: (context, state) =>
          EditProfilePage(user: state.extra as UserEntity?),
    ),
  ];
}
