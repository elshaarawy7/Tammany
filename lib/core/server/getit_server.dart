import 'package:dio/dio.dart';
import 'package:get_it/get_it.dart';
import 'package:tamenny/core/networck/dio_client.dart';
import 'package:tamenny/feat/auth/data/datasource/datasource_auth.dart';
import 'package:tamenny/feat/auth/data/datasource/datasource_auth_imple.dart';
import 'package:tamenny/feat/auth/data/repo/auth_repo.dart';
import 'package:tamenny/feat/auth/data/repo/auth_repo_imple.dart';
import 'package:tamenny/feat/auth/domain/usecase/login_uscase.dart';
import 'package:tamenny/feat/auth/domain/usecase/regester_usecase.dart';
import 'package:tamenny/feat/auth/presentation/cubit/login/login_cubit.dart';
import 'package:tamenny/feat/auth/presentation/cubit/regester/regester_cubit.dart';
import 'package:tamenny/feat/first_aid/data/datasource/first_aid_local_datasource.dart';
import 'package:tamenny/feat/first_aid/data/repo/first_aid_repo.dart';
import 'package:tamenny/feat/first_aid/domain/usecase/get_first_aid_items_usecase.dart';
import 'package:tamenny/feat/first_aid/presentation/cubit/first_aid_cubit.dart';
import 'package:tamenny/feat/profile/data/datasource/profile_datasource.dart';
import 'package:tamenny/feat/profile/data/datasource/profile_datasource_impl.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo_impl.dart';
import 'package:tamenny/feat/profile/domain/usecase/get_profile_usecase.dart';
import 'package:tamenny/feat/profile/domain/usecase/update_profile_usecase.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_cubit.dart';

part 'auth_gitit_server.dart';
part 'first_aid_getit_server.dart';
part 'profile_getit_server.dart';

final getIt = GetIt.instance;

Future<void> setupGetIt() async {
  getIt.registerLazySingleton<Dio>(
    () => DioClient().dio,
  );

  await setupAuth();
  await setupProfile();
  await setupFirstAid();
  
}
