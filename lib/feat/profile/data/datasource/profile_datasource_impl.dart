import 'package:dartz/dartz.dart';
import 'package:dio/dio.dart';
import 'package:tamenny/core/const/api_constant.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/model/auth_user_model.dart';
import 'package:tamenny/feat/profile/data/datasource/profile_datasource.dart';

class ProfileDatasourceImpl implements ProfileDatasource {
  final Dio dio;

  ProfileDatasourceImpl(this.dio);

  @override
  Future<Either<Failure, AuthUserModel>> getProfile() {
    return _requestUser(
      request: () => dio.get<Map<String, dynamic>>(ApiConstant.authMe),
      emptyResponseMessage: 'لم يرد الخادم ببيانات الحساب، حاول مرة أخرى.',
      fallbackErrorMessage:
          'تعذر تحميل بيانات الحساب حاليًا، يرجى المحاولة مرة أخرى.',
    );
  }

  @override
  Future<Either<Failure, AuthUserModel>> updateProfile({
    required String fullName,
    required String email,
  }) {
    return _requestUser(
      request: () => dio.patch<Map<String, dynamic>>(
        ApiConstant.updateProfile,
        data: {
          'fullName': fullName,
          'email': email,
        },
      ),
      emptyResponseMessage: 'لم يرد الخادم ببيانات الحساب المحدّثة، حاول مرة أخرى.',
      fallbackErrorMessage:
          'تعذر تحديث بيانات الحساب حاليًا، يرجى المحاولة مرة أخرى.',
    );
  }

  Future<Either<Failure, AuthUserModel>> _requestUser({
    required Future<Response<Map<String, dynamic>>> Function() request,
    required String emptyResponseMessage,
    required String fallbackErrorMessage,
  }) async {
    try {
      final response = await request();
      final responseData = response.data;
      if (responseData == null) {
        return Left(
          ServerFailure(
            message: emptyResponseMessage,
            statusCode: response.statusCode,
          ),
        );
      }
      return Right(AuthUserModel.fromJson(responseData));
    } on DioException catch (error) {
      return Left(
        _mapDioException(error, fallbackMessage: fallbackErrorMessage),
      );
    } catch (_) {
      return const Left(
        ServerFailure(
          message: 'حدث خطأ غير متوقع في قراءة بيانات الحساب.',
        ),
      );
    }
  }

  Failure _mapDioException(
    DioException error, {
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
    final lower = rawMessage?.toLowerCase() ?? '';

    if (statusCode == 401) {
      return const UnauthorizedFailure(
        message: 'انتهت صلاحية الجلسة، يرجى تسجيل الدخول مرة أخرى.',
      );
    }
    if (statusCode == 409 ||
        lower.contains('already') ||
        lower.contains('exists') ||
        lower.contains('registered') ||
        lower.contains('duplicate') ||
        lower.contains('taken')) {
      return const ValidationFailure(
        message: 'هذا البريد الإلكتروني مستخدم بالفعل، يرجى استخدام بريد آخر.',
      );
    }
    if (statusCode == 404) {
      return const NotFoundFailure(
        message: 'لم يتم العثور على بيانات الحساب.',
      );
    }
    if (statusCode == 400 || statusCode == 422) {
      if (lower.contains('email')) {
        return const ValidationFailure(
          message: 'البريد الإلكتروني غير صحيح، يرجى إدخال بريد إلكتروني صالح.',
        );
      }
      if (lower.contains('fullname') ||
          lower.contains('full_name') ||
          lower.contains('name')) {
        return const ValidationFailure(
          message: 'الاسم المدخل غير صالح، يرجى إدخال اسم صحيح.',
        );
      }
      return ValidationFailure(
        message: (rawMessage != null &&
                RegExp(r'[\u0600-\u06FF]').hasMatch(rawMessage))
            ? rawMessage
            : 'البيانات المدخلة غير صحيحة، يرجى مراجعتها والمحاولة مرة أخرى.',
      );
    }
    if (statusCode != null && statusCode >= 500) {
      return ServerFailure(
        message: 'حدث خطأ في الخادم، يرجى المحاولة مرة أخرى لاحقًا.',
        statusCode: statusCode,
      );
    }
    if (rawMessage != null && RegExp(r'[\u0600-\u06FF]').hasMatch(rawMessage)) {
      return ServerFailure(message: rawMessage, statusCode: statusCode);
    }

    return ServerFailure(
      message: fallbackMessage,
      statusCode: statusCode,
    );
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
