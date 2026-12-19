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

part 'auth_gitit_server.dart';

final getIt = GetIt.instance;

Future<void> setupGetIt() async {
  getIt.registerLazySingleton<Dio>(
    () => DioClient().dio,
  );

  await setupAuth(); 
  
}
