import 'package:dio/dio.dart';

class ApiException implements Exception {
  final String message;
  final int? statusCode;

  ApiException({required this.message, this.statusCode});

  static ApiException fromDioError(DioException e) {
    final statusCode = e.response?.statusCode;
    final data = e.response?.data;
    String? serverDetail;
    if (data is Map<String, dynamic> && data['detail'] != null) {
      serverDetail = data['detail'].toString();
    }

    if (e.type == DioExceptionType.connectionTimeout ||
        e.type == DioExceptionType.receiveTimeout ||
        e.type == DioExceptionType.sendTimeout) {
      return ApiException(
        message: 'Connection timed out. Please verify the backend server is reachable.',
        statusCode: null,
      );
    }

    if (e.type == DioExceptionType.connectionError ||
        e.type == DioExceptionType.unknown) {
      return ApiException(
        message: 'Unable to connect to the server. Check your network or server address.',
        statusCode: null,
      );
    }

    switch (statusCode) {
      case 400:
        return ApiException(
          message: serverDetail ?? 'Invalid request. Please check your input.',
          statusCode: 400,
        );
      case 401:
        return ApiException(
          message: serverDetail ?? 'Invalid login credentials or expired session.',
          statusCode: 401,
        );
      case 403:
        return ApiException(
          message: serverDetail ?? 'You do not have permission for this action.',
          statusCode: 403,
        );
      case 404:
        return ApiException(
          message: serverDetail ?? 'Requested resource was not found.',
          statusCode: 404,
        );
      case 409:
        return ApiException(
          message: serverDetail ?? 'This record or slot already exists.',
          statusCode: 409,
        );
      case 422:
        return ApiException(
          message: serverDetail ?? 'Could not process the submitted data.',
          statusCode: 422,
        );
      case 500:
        return ApiException(
          message: serverDetail ?? 'Server error. Please try again shortly.',
          statusCode: 500,
        );
      default:
        return ApiException(
          message: serverDetail ?? e.message ?? 'An unexpected error occurred.',
          statusCode: statusCode,
        );
    }
  }

  @override
  String toString() => message;
}
