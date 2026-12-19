import 'package:dio/dio.dart';
import 'package:tamenny/core/const/api_constant.dart';

class DioClient {
  late final Dio dio;
  static String? userToken;

  DioClient({
    Future<void> Function()? onSessionExpired,
    List<Interceptor>? interceptors,
  }) {
    dio = Dio(
      BaseOptions(
        baseUrl: ApiConstant.ApiBaseUrl,
        connectTimeout: const Duration(seconds: 30),
        receiveTimeout: const Duration(seconds: 30),
        headers: const {
          'Accept': 'application/json',
          'Content-Type': 'application/json',
          'Accept-Language': 'ar',
        },
      ),
    );

    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          final formattedToken = _formatBearerToken(userToken);
          if (formattedToken != null) {
            options.headers['Authorization'] = formattedToken;
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          if (error.response?.statusCode == 401 && onSessionExpired != null) {
            await onSessionExpired();
          }
          handler.next(error);
        },
      ),
    );

    if (interceptors != null && interceptors.isNotEmpty) {
      dio.interceptors.addAll(interceptors);
    }
  }

  static void setToken(String? token) {
    userToken = _formatBearerToken(token);
  }

  static String? getToken() => userToken;

  static String? _formatBearerToken(String? token) {
    if (token == null) return null;
    final clean = token.trim();
    if (clean.isEmpty) return null;
    return clean.toLowerCase().startsWith('bearer ') ? clean : 'Bearer $clean';
  }
}
