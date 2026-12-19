import 'package:dartz/dartz.dart';
import 'package:dio/dio.dart';
import 'package:tamenny/core/const/api_constant.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/auth/data/datasource/datasource_auth.dart';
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
  }) async {
    try {
      final response = await dio.post<Map<String, dynamic>>(
        ApiConstant.regester,
        data: {
          'fullName': fullName,
          'email': email,
          'password': password,
          'acceptTerms': acceptTerms,
        },
      );
      final data = response.data;
      if (data == null) {
        return Left(
          ServerFailure(
            message: 'The server returned an empty registration response.',
            statusCode: response.statusCode,
          ),
        );
      }
      return Right(RegisterModel.fromJson(data));
    } on DioException catch (error) {
      final responseData = error.response?.data;
      final message = responseData is Map
          ? responseData['message']?.toString()
          : null;
      if (error.type == DioExceptionType.connectionError ||
          error.type == DioExceptionType.connectionTimeout ||
          error.type == DioExceptionType.sendTimeout ||
          error.type == DioExceptionType.receiveTimeout) {
        return Left(
          NetworkFailure(message: message ?? 'Unable to connect to the server.'),
        );
      }
      return Left(
        ServerFailure(
          message: message ?? error.message ?? 'Registration failed.',
          statusCode: error.response?.statusCode,
        ),
      );
    } catch (error) {
      return Left(ServerFailure(message: 'Invalid registration response: $error'));
    }
  }
}
