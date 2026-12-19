part of 'getit_server.dart';

Future<void> setupAuth() async {
  // Data sources
  getIt.registerLazySingleton<DatasourceAuthImple>(
    () => DatasourceAuthImple(getIt<Dio>()),
  );
  getIt.registerLazySingleton<DatasourceAuth>(
    () => getIt<DatasourceAuthImple>(),
  );

  // Repositories
  getIt.registerLazySingleton<AuthRepo>(
    () => AuthRepoImple(getIt<DatasourceAuthImple>()),
  );

  // Use cases
  getIt.registerLazySingleton<RegisterUseCase>(
    () => RegisterUseCase(getIt<AuthRepo>()),
  );
  getIt.registerLazySingleton<LoginUseCase>(
    () => LoginUseCase(getIt<AuthRepo>()),
  );

  // Cubits
  getIt.registerFactory<RegisterCubit>(
    () => RegisterCubit(getIt<RegisterUseCase>()),
  );
  getIt.registerFactory<LoginCubit>(
    () => LoginCubit(getIt<LoginUseCase>()),
  );
}
