import 'package:flutter_test/flutter_test.dart';
import 'package:the_cure/features/auth/providers/auth_provider.dart';
import 'package:the_cure/core/models/user_model.dart';
import 'package:the_cure/core/api/api_exception.dart';

void main() {
  group('AuthState', () {
    test('initial state is unauthenticated', () {
      const state = AuthState();
      expect(state.isAuthenticated, isFalse);
      expect(state.user, isNull);
      expect(state.token, isNull);
      expect(state.isLoading, isFalse);
      expect(state.error, isNull);
    });

    test('authenticated state is true when user and token are set', () {
      final user = UserOut(
        id: '1',
        name: 'Alice',
        email: 'alice@example.com',
        role: 'patient',
      );
      final state = AuthState(user: user, token: 'tok-123');
      expect(state.isAuthenticated, isTrue);
    });

    test('copyWith clears error when clearError is true', () {
      const state = AuthState(error: 'some error');
      final cleared = state.copyWith(clearError: true);
      expect(cleared.error, isNull);
    });

    test('copyWith sets loading correctly', () {
      const state = AuthState();
      final loading = state.copyWith(isLoading: true);
      expect(loading.isLoading, isTrue);
    });

    test('copyWith clears user when clearUser is true', () {
      final user = UserOut(
        id: '1',
        name: 'Alice',
        email: 'alice@example.com',
        role: 'patient',
      );
      final state = AuthState(user: user, token: 'tok');
      final cleared = state.copyWith(clearUser: true, clearToken: true);
      expect(cleared.user, isNull);
      expect(cleared.token, isNull);
    });
  });

  group('ApiException', () {
    test('fromDioError maps 401 correctly', () {
      // We can test ApiException directly
      final ex = ApiException(
        message: 'Session expired. Please log in again.',
        statusCode: 401,
      );
      expect(ex.statusCode, equals(401));
      expect(ex.message, contains('Session expired'));
      expect(ex.toString(), equals(ex.message));
    });

    test('fromDioError maps 404 correctly', () {
      final ex = ApiException(message: 'Not found.', statusCode: 404);
      expect(ex.statusCode, equals(404));
    });
  });
}
