part of 'getit_server.dart';

Future<void> setupFirstAid() async {
  // Data sources
  getIt.registerLazySingleton<FirstAidLocalDatasource>(
    () => FirstAidLocalDatasourceImpl(),
  );

  // Repositories
  getIt.registerLazySingleton<FirstAidRepo>(
    () => FirstAidRepoImpl(getIt<FirstAidLocalDatasource>()),
  );

  // Use cases
  getIt.registerLazySingleton<GetFirstAidItemsUseCase>(
    () => GetFirstAidItemsUseCase(getIt<FirstAidRepo>()),
  );

  // Cubits
  getIt.registerFactory<FirstAidCubit>(
    () => FirstAidCubit(getIt<GetFirstAidItemsUseCase>()),
  );
}
