import 'package:dio/dio.dart';

class ApiException implements Exception {
  final String message;
  final int? statusCode;

  ApiException({required this.message, this.statusCode});

  static ApiException fromDioError(DioException e) {
    final statusCode = e.response?.statusCode;

    if (e.type == DioExceptionType.connectionError ||
        e.type == DioExceptionType.unknown) {
      return ApiException(
        message: 'No connection. Please check your internet.',
        statusCode: null,
      );
    }

    switch (statusCode) {
      case 401:
        return ApiException(
          message: 'Session expired. Please log in again.',
          statusCode: 401,
        );
      case 403:
        return ApiException(
          message: 'You do not have permission.',
          statusCode: 403,
        );
      case 404:
        return ApiException(message: 'Not found.', statusCode: 404);
      case 422:
        return ApiException(
          message: 'Invalid data provided.',
          statusCode: 422,
        );
      case 500:
        return ApiException(
          message: 'Server error. Please try again later.',
          statusCode: 500,
        );
      default:
        return ApiException(
          message: e.message ?? 'An unexpected error occurred.',
          statusCode: statusCode,
        );
    }
  }

  @override
  String toString() => message;
}
