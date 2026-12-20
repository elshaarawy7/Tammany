import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/server/getit_server.dart';
import 'package:tamenny/core/theme/app_color.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/presentation/cubit/first_aid_cubit.dart';
import 'package:tamenny/feat/first_aid/presentation/widgets/first_aid_page_body.dart';

/// Root First Aid Library screen powered by offline JSON asset data.
class FirstAidPage extends StatelessWidget {
  const FirstAidPage({
    super.key,
    this.onItemTap,
  });

  static const String routeName = '/first_aid';

  final ValueChanged<FirstAidItem>? onItemTap;

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => getIt<FirstAidCubit>()..loadFirstAidItems(),
      child: Scaffold(
        backgroundColor: AppColors.scaffoldBackground,
        body: SafeArea(
          child: FirstAidPageBody(onItemTap: onItemTap),
        ),
      ),
    );
  }
}
