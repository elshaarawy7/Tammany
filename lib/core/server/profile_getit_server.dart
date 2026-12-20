part of 'getit_server.dart';

Future<void> setupProfile() async {
  // Data sources
  getIt.registerLazySingleton<ProfileDatasource>(
    () => ProfileDatasourceImpl(getIt<Dio>()),
  );

  // Repositories
  getIt.registerLazySingleton<ProfileRepo>(
    () => ProfileRepoImpl(getIt<ProfileDatasource>()),
  );

  // Use cases
  getIt.registerLazySingleton<GetProfileUseCase>(
    () => GetProfileUseCase(getIt<ProfileRepo>()),
  );
  getIt.registerLazySingleton<UpdateProfileUseCase>(
    () => UpdateProfileUseCase(getIt<ProfileRepo>()),
  );

  // Cubits
  getIt.registerFactory<ProfileCubit>(
    () => ProfileCubit(getIt<GetProfileUseCase>()),
  );
  getIt.registerFactory<UpdateProfileCubit>(
    () => UpdateProfileCubit(getIt<UpdateProfileUseCase>()),
  );
}
