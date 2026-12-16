import 'package:dartz/dartz.dart';
import 'package:dio/dio.dart';
import 'package:tamenny/core/const/api_constant.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/datasource/datasource_auth.dart';
import 'package:tamenny/feat/auth/data/model/login_model.dart';
import 'package:tamenny/feat/auth/data/model/regester_model.dart';

class DatasourceAuthImple implements DatasourceAuth {
  final Dio dio;

  DatasourceAuthImple(this.dio);

  @override
  Future<Either<Failure, RegisterModel>> register({
    required String fullName,
    required String email,
    required String password,
    required bool acceptTerms,
  }) {
    return _postAuthRequest(
      path: ApiConstant.regester,
      data: {
        'fullName': fullName,
        'email': email,
        'password': password,
        'acceptTerms': acceptTerms,
      },
      fromJson: RegisterModel.fromJson,
      emptyResponseMessage: 'لم يرد الخادم ببيانات التسجيل، حاول مرة أخرى.',
      fallbackErrorMessage:
          'تعذر إنشاء الحساب حاليًا، يرجى التحقق من البيانات والمحاولة مرة أخرى.',
    );
  }

  @override
  Future<Either<Failure, LoginModel>> login({
    required String email,
    required String password,
  }) {
    return _postAuthRequest(
      path: ApiConstant.login,
      data: {
        'email': email,
        'password': password,
      },
      fromJson: LoginModel.fromJson,
      emptyResponseMessage: 'لم يرد الخادم ببيانات تسجيل الدخول، حاول مرة أخرى.',
      fallbackErrorMessage:
          'تعذر تسجيل الدخول حاليًا، يرجى المحاولة مرة أخرى.',
    );
  }

  Future<Either<Failure, T>> _postAuthRequest<T>({
    required String path,
    required Map<String, dynamic> data,
    required T Function(Map<String, dynamic>) fromJson,
    required String emptyResponseMessage,
    required String fallbackErrorMessage,
  }) async {
    try {
      final response = await dio.post<Map<String, dynamic>>(
        path,
        data: data,
      );
      final responseData = response.data;
      if (responseData == null) {
        return Left(
          ServerFailure(
            message: emptyResponseMessage,
            statusCode: response.statusCode,
          ),
        );
      }
      return Right(fromJson(responseData));
    } on DioException catch (error) {
      return Left(
        _mapDioException(
          error,
          path: path,
          fallbackMessage: fallbackErrorMessage,
        ),
      );
    } catch (_) {
      return Left(
        ServerFailure(message: 'حدث خطأ غير متوقع في قراءة استجابة الخادم.'),
      );
    }
  }

  Failure _mapDioException(
    DioException error, {
    required String path,
    required String fallbackMessage,
  }) {
    if (error.type == DioExceptionType.connectionError) {
      return const NetworkFailure(
        message: 'لا يوجد اتصال بالإنترنت، تأكد من الشبكة وحاول مرة أخرى.',
      );
    }
    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.sendTimeout ||
        error.type == DioExceptionType.receiveTimeout) {
      return const TimeoutFailure(
        message: 'انتهت مهلة الاتصال بالخادم، يرجى المحاولة مرة أخرى.',
      );
    }

    final statusCode = error.response?.statusCode;
    final rawMessage = _extractErrorMessage(error.response?.data);
    final localizedMessage = _localizeServerError(
      statusCode: statusCode,
      rawMessage: rawMessage,
      path: path,
      fallbackMessage: fallbackMessage,
    );

    return ServerFailure(
      message: localizedMessage,
      statusCode: statusCode,
    );
  }

  String _localizeServerError({
    required int? statusCode,
    required String? rawMessage,
    required String path,
    required String fallbackMessage,
  }) {
    final lower = rawMessage?.toLowerCase() ?? '';

    if (statusCode == 409 ||
        lower.contains('already') ||
        lower.contains('exists') ||
        lower.contains('registered') ||
        lower.contains('duplicate') ||
        lower.contains('taken')) {
      return 'هذا البريد الإلكتروني مسجل بالفعل، يمكنك تسجيل الدخول أو استخدام بريد آخر.';
    }

    if (path == ApiConstant.login &&
        (statusCode == 401 ||
            lower.contains('incorrect') ||
            lower.contains('invalid credentials') ||
            lower.contains('wrong password') ||
            lower.contains('unauthorized') ||
            (statusCode == 400 &&
                (lower.contains('email') || lower.contains('password'))))) {
      return 'البريد الإلكتروني أو كلمة السر غير صحيحة.';
    }

    if (statusCode == 404 || lower.contains('not found')) {
      return 'لا يوجد حساب مسجل بهذا البريد الإلكتروني.';
    }

    if (lower.contains('email')) {
      return 'البريد الإلكتروني غير صحيح، يرجى إدخال بريد إلكتروني صالح.';
    }

    if (lower.contains('fullname') ||
        lower.contains('full_name') ||
        lower.contains('name')) {
      return 'الاسم المدخل غير صالح، يرجى إدخال اسم صحيح.';
    }

    if (lower.contains('password')) {
      return 'كلمة السر غير صالحة، تأكد من أنها 8 أحرف على الأقل.';
    }

    if (lower.contains('terms') || lower.contains('acceptterms')) {
      return 'يجب الموافقة على الشروط والأحكام للمتابعة.';
    }

    if (rawMessage != null && RegExp(r'[\u0600-\u06FF]').hasMatch(rawMessage)) {
      return rawMessage;
    }

    if (statusCode == 422) {
      return 'البيانات المدخلة غير صحيحة، يرجى مراجعتها والمحاولة مرة أخرى.';
    }

    if (statusCode != null && statusCode >= 500) {
      return 'حدث خطأ في الخادم، يرجى المحاولة مرة أخرى لاحقًا.';
    }

    return fallbackMessage;
  }

  String? _extractErrorMessage(dynamic responseData) {
    if (responseData is String && responseData.trim().isNotEmpty) {
      return responseData.trim();
    }
    if (responseData is! Map) return null;

    final directMessage =
        (responseData['message'] ?? responseData['error'])?.toString().trim();
    if (directMessage != null && directMessage.isNotEmpty) {
      return directMessage;
    }

    final detail = responseData['detail'];
    if (detail is String && detail.trim().isNotEmpty) {
      return detail.trim();
    }
    if (detail is List && detail.isNotEmpty) {
      final parts = <String>[];
      for (final item in detail) {
        if (item is Map) {
          final loc = item['loc']?.toString() ?? '';
          final msg = item['msg']?.toString().trim() ?? '';
          final combined = '$loc $msg'.trim();
          if (combined.isNotEmpty) {
            parts.add(combined);
          }
        } else if (item != null) {
          final text = item.toString().trim();
          if (text.isNotEmpty) parts.add(text);
        }
      }
      if (parts.isNotEmpty) {
        return parts.join('، ');
      }
    }

    return null;
  }
}
