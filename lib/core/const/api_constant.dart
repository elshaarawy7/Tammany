class ApiConstant {
  static const String baseUrl = "https://first-aid-medical-backend-production.up.railway.app";
  static const String ApiBaseUrl = '$baseUrl/api/v1';

  // auth endpoints

  static const String regester = '/auth/register';
  static const String login = '/auth/login';
  static const String authMe = '/auth/me'; 
  static const String updateProfile ='/users/me' ;

  // health endpoints
  static const String health ='/health';
}