import 'dart:convert';
import 'dart:typed_data';

import 'package:dartz/dartz.dart';
import 'package:dio/dio.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tamenny/core/const/api_constant.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/core/networck/dio_client.dart';
import 'package:tamenny/core/router/home_router.dart';
import 'package:tamenny/feat/auth/data/model/auth_user_model.dart';
import 'package:tamenny/feat/auth/domain/entity/user_entity.dart';
import 'package:tamenny/feat/profile/data/datasource/profile_datasource_impl.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo.dart';
import 'package:tamenny/feat/profile/data/repo/profile_repo_impl.dart';
import 'package:tamenny/feat/profile/domain/usecase/get_profile_usecase.dart';
import 'package:tamenny/feat/profile/domain/usecase/update_profile_usecase.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/cubit/profile_state.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_cubit.dart';
import 'package:tamenny/feat/profile/presentation/cubit/update_profile_state.dart';
import 'package:tamenny/feat/profile/presentation/widgets/edit_profile_page_body.dart';
import 'package:tamenny/feat/profile/presentation/widgets/profile_page_body.dart';

class _FakeHttpClientAdapter implements HttpClientAdapter {
  _FakeHttpClientAdapter(this.handler);

  final Future<ResponseBody> Function(RequestOptions options) handler;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) =>
      handler(options);

  @override
  void close({bool force = false}) {}
}

class _FakeProfileRepo implements ProfileRepo {
  _FakeProfileRepo({
    List<Either<Failure, UserEntity>>? getResults,
    Either<Failure, UserEntity>? updateResult,
  })  : _getResults = getResults ?? [],
        _updateResult = updateResult;

  final List<Either<Failure, UserEntity>> _getResults;
  final Either<Failure, UserEntity>? _updateResult;
  int getCallCount = 0;
  int updateCallCount = 0;
  String? lastFullName;
  String? lastEmail;

  @override
  Future<Either<Failure, UserEntity>> getProfile() async {
    final index =
        getCallCount < _getResults.length ? getCallCount : _getResults.length - 1;
    getCallCount++;
    return _getResults[index];
  }

  @override
  Future<Either<Failure, UserEntity>> updateProfile({
    required String fullName,
    required String email,
  }) async {
    updateCallCount++;
    lastFullName = fullName;
    lastEmail = email;
    return _updateResult!;
  }
}

void main() {
  tearDown(() {
    DioClient.setToken(null);
  });

  group('ProfileDatasourceImpl', () {
    test('sends GET /auth/me with Bearer token and parses AuthUserModel', () async {
      RequestOptions? capturedOptions;
      final dioClient = DioClient();
      dioClient.dio.httpClientAdapter = _FakeHttpClientAdapter((options) async {
        capturedOptions = options;
        return ResponseBody.fromString(
          jsonEncode({
            'userId': 42,
            'fullName': 'أحمد محمد',
            'email': 'ahmed@example.com',
            'createdAt': '2026-12-19T12:18:22.913Z',
          }),
          200,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });

      DioClient.setToken('test-access-token');
      final datasource = ProfileDatasourceImpl(dioClient.dio);
      final result = await datasource.getProfile();

      expect(capturedOptions?.method, 'GET');
      expect(capturedOptions?.path, ApiConstant.authMe);
      expect(capturedOptions?.headers['Authorization'], 'Bearer test-access-token');
      expect(result.isRight(), isTrue);

      result.fold(
        (_) => fail('Expected Right(AuthUserModel)'),
        (user) {
          expect(user, isA<AuthUserModel>());
          expect(user.userId, 42);
          expect(user.fullName, 'أحمد محمد');
          expect(user.email, 'ahmed@example.com');
          expect(user.createdAt, DateTime.parse('2026-12-19T12:18:22.913Z'));
        },
      );
    });

    test('maps 401 response to UnauthorizedFailure', () async {
      final dioClient = DioClient();
      dioClient.dio.httpClientAdapter = _FakeHttpClientAdapter((options) async {
        throw DioException(
          requestOptions: options,
          response: Response(requestOptions: options, statusCode: 401),
          type: DioExceptionType.badResponse,
        );
      });

      final datasource = ProfileDatasourceImpl(dioClient.dio);
      final result = await datasource.getProfile();

      expect(result.isLeft(), isTrue);
      result.fold(
        (failure) => expect(failure, isA<UnauthorizedFailure>()),
        (_) => fail('Expected Left(UnauthorizedFailure)'),
      );
    });

    test(
      'sends PATCH /users/me with Bearer token, fullName and email only (no userId)',
      () async {
        RequestOptions? capturedOptions;
        final dioClient = DioClient();
        dioClient.dio.httpClientAdapter = _FakeHttpClientAdapter((options) async {
          capturedOptions = options;
          return ResponseBody.fromString(
            jsonEncode({
              'userId': 7,
              'fullName': 'Ahmed Mohamed',
              'email': 'ahmed@example.com',
              'createdAt': '2026-12-19T10:51:39.868Z',
            }),
            200,
            headers: {
              Headers.contentTypeHeader: [Headers.jsonContentType],
            },
          );
        });

        DioClient.setToken('patch-access-token');
        final datasource = ProfileDatasourceImpl(dioClient.dio);
        final result = await datasource.updateProfile(
          fullName: 'Ahmed Mohamed',
          email: 'ahmed@example.com',
        );

        expect(capturedOptions?.method, 'PATCH');
        expect(capturedOptions?.path, ApiConstant.updateProfile);
        expect(
          capturedOptions?.headers['Authorization'],
          'Bearer patch-access-token',
        );
        expect(
          capturedOptions?.data,
          {'fullName': 'Ahmed Mohamed', 'email': 'ahmed@example.com'},
        );
        expect((capturedOptions?.data as Map).containsKey('userId'), isFalse);
        expect(result.isRight(), isTrue);
        result.fold(
          (_) => fail('Expected Right(AuthUserModel)'),
          (user) {
            expect(user.fullName, 'Ahmed Mohamed');
            expect(user.email, 'ahmed@example.com');
          },
        );
      },
    );

    test('maps 409 duplicate email to ValidationFailure', () async {
      final dioClient = DioClient();
      dioClient.dio.httpClientAdapter = _FakeHttpClientAdapter((options) async {
        throw DioException(
          requestOptions: options,
          response: Response(
            requestOptions: options,
            statusCode: 409,
            data: {'detail': 'Email already exists'},
          ),
          type: DioExceptionType.badResponse,
        );
      });

      final datasource = ProfileDatasourceImpl(dioClient.dio);
      final result = await datasource.updateProfile(
        fullName: 'Ahmed Mohamed',
        email: 'taken@example.com',
      );

      expect(result.isLeft(), isTrue);
      result.fold(
        (failure) => expect(failure, isA<ValidationFailure>()),
        (_) => fail('Expected Left(ValidationFailure)'),
      );
    });
  });

  group('Profile & UpdateProfile Cubits', () {
    test('ProfileCubit emits Loading then Success with user from repository', () async {
      final expectedUser = AuthUserModel(
        userId: 7,
        fullName: 'سارة علي',
        email: 'sara@example.com',
        createdAt: DateTime.parse('2026-12-19T12:18:22.913Z'),
      );
      final dioClient = DioClient();
      dioClient.dio.httpClientAdapter = _FakeHttpClientAdapter((options) async {
        return ResponseBody.fromString(
          jsonEncode(expectedUser.toJson()),
          200,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
          },
        );
      });
      DioClient.setToken('valid-token');

      final repo = ProfileRepoImpl(ProfileDatasourceImpl(dioClient.dio));
      final cubit = ProfileCubit(GetProfileUseCase(repo));
      final states = <ProfileState>[];
      final sub = cubit.stream.listen(states.add);

      await cubit.getProfile();
      await Future<void>.delayed(Duration.zero);

      expect(states, [const ProfileLoading(), ProfileSuccess(expectedUser)]);
      await sub.cancel();
      await cubit.close();
    });

    test('UpdateProfileCubit trims fields and emits Loading then Success', () async {
      final updatedUser = UserEntity(
        userId: 7,
        fullName: 'أحمد علي',
        email: 'ahmed.ali@example.com',
        createdAt: DateTime.parse('2026-12-19T10:51:39.868Z'),
      );
      final fakeRepo = _FakeProfileRepo(updateResult: Right(updatedUser));
      final cubit = UpdateProfileCubit(UpdateProfileUseCase(fakeRepo));
      final states = <UpdateProfileState>[];
      final sub = cubit.stream.listen(states.add);

      await cubit.updateProfile(
        fullName: '  أحمد علي  ',
        email: '  ahmed.ali@example.com  ',
      );
      await Future<void>.delayed(Duration.zero);

      expect(fakeRepo.lastFullName, 'أحمد علي');
      expect(fakeRepo.lastEmail, 'ahmed.ali@example.com');
      expect(
        states,
        [const UpdateProfileLoading(), UpdateProfileSuccess(updatedUser)],
      );
      await sub.cancel();
      await cubit.close();
    });
  });

  group('Profile widgets', () {
    testWidgets('shows error state, retries, and displays real user data', (
      tester,
    ) async {
      final refreshedUser = UserEntity(
        userId: 99,
        fullName: 'محمد حسن',
        email: 'mohamed@example.com',
        createdAt: DateTime.parse('2026-12-19T12:18:22.913Z'),
      );
      final fakeRepo = _FakeProfileRepo(
        getResults: [
          const Left(NetworkFailure(message: 'لا يوجد اتصال بالإنترنت')),
          Right(refreshedUser),
        ],
      );
      final cubit = ProfileCubit(GetProfileUseCase(fakeRepo));

      await tester.pumpWidget(
        MaterialApp(
          home: Directionality(
            textDirection: TextDirection.rtl,
            child: Scaffold(
              body: BlocProvider.value(
                value: cubit,
                child: const ProfilePageBody(),
              ),
            ),
          ),
        ),
      );

      expect(find.byType(CircularProgressIndicator), findsOneWidget);

      await cubit.getProfile();
      await tester.pumpAndSettle();

      expect(find.text('لا يوجد اتصال بالإنترنت'), findsOneWidget);
      expect(find.text('إعادة المحاولة'), findsOneWidget);

      await tester.tap(find.text('إعادة المحاولة'));
      await tester.pumpAndSettle();

      expect(fakeRepo.getCallCount, 2);
      expect(find.text('محمد حسن'), findsNWidgets(2));
      expect(find.text('mohamed@example.com'), findsNWidgets(2));
      expect(find.text('[الاسم الكامل]'), findsNothing);
      expect(find.text('name@email.com'), findsNothing);

      await cubit.close();
    });

    testWidgets(
      'navigates to EditProfile, saves updated name & email, and updates Profile UI',
      (tester) async {
        final initialUser = UserEntity(
          userId: 10,
          fullName: 'محمد علي',
          email: 'old@example.com',
          createdAt: DateTime.parse('2026-12-19T10:00:00.000Z'),
        );
        final updatedUser = UserEntity(
          userId: 10,
          fullName: 'أحمد محمد',
          email: 'ahmed@example.com',
          createdAt: DateTime.parse('2026-12-19T10:00:00.000Z'),
        );
        final fakeRepo = _FakeProfileRepo(
          getResults: [Right(initialUser)],
          updateResult: Right(updatedUser),
        );
        final profileCubit = ProfileCubit(GetProfileUseCase(fakeRepo));
        final updateCubit = UpdateProfileCubit(UpdateProfileUseCase(fakeRepo));

        final router = GoRouter(
          initialLocation: '/profile',
          routes: [
            GoRoute(
              path: '/profile',
              builder: (context, state) => Directionality(
                textDirection: TextDirection.rtl,
                child: Scaffold(
                  body: BlocProvider.value(
                    value: profileCubit,
                    child: const ProfilePageBody(),
                  ),
                ),
              ),
            ),
            GoRoute(
              path: HomeRouter.editProfilePage,
              builder: (context, state) {
                final user = state.extra as UserEntity;
                return Directionality(
                  textDirection: TextDirection.rtl,
                  child: Scaffold(
                    body: BlocProvider.value(
                      value: updateCubit,
                      child: EditProfilePageBody(
                        initialFullName: user.fullName,
                        initialEmail: user.email,
                      ),
                    ),
                  ),
                );
              },
            ),
          ],
        );

        await tester.pumpWidget(MaterialApp.router(routerConfig: router));
        await profileCubit.getProfile();
        await tester.pumpAndSettle();

        expect(find.text('محمد علي'), findsNWidgets(2));
        expect(find.text('old@example.com'), findsNWidgets(2));

        await tester.tap(find.text('تحديث البيانات'));
        await tester.pumpAndSettle();

        final fields = find.byType(TextFormField);
        expect(fields, findsNWidgets(2));
        await tester.enterText(fields.at(0), 'أحمد محمد');
        await tester.enterText(fields.at(1), 'ahmed@example.com');

        await tester.tap(find.text('حفظ التعديلات'));
        await tester.pumpAndSettle();

        expect(fakeRepo.updateCallCount, 1);
        expect(fakeRepo.lastFullName, 'أحمد محمد');
        expect(fakeRepo.lastEmail, 'ahmed@example.com');
        expect(find.text('أحمد محمد'), findsNWidgets(2));
        expect(find.text('ahmed@example.com'), findsNWidgets(2));
        expect(find.text('old@example.com'), findsNothing);

        await profileCubit.close();
        await updateCubit.close();
      },
    );
  });
}
