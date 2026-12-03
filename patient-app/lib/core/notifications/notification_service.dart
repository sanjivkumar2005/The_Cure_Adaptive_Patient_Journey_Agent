import 'dart:async';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import '../api/dio_client.dart';

class NotificationService {
  static final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();

  static const String _channelId = 'medication_reminders';
  static const String _channelName = 'Medication Reminders';

  static Timer? _pollTimer;

  static Future<void> init() async {
    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );

    const initSettings = InitializationSettings(android: androidSettings);

    await _plugin.initialize(initSettings);

    // Create notification channel
    const channel = AndroidNotificationChannel(
      _channelId,
      _channelName,
      importance: Importance.high,
      enableVibration: true,
    );

    await _plugin
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.createNotificationChannel(channel);
  }

  static FlutterLocalNotificationsPlugin get plugin => _plugin;

  static Future<void> showNotification(
    int id,
    String title,
    String body,
  ) async {
    const androidDetails = AndroidNotificationDetails(
      _channelId,
      _channelName,
      importance: Importance.high,
      priority: Priority.high,
    );

    const details = NotificationDetails(android: androidDetails);
    await _plugin.show(id, title, body, details);
  }

  static void startPolling() {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(seconds: 60), (_) async {
      await _fetchAndShowNotifications();
    });
  }

  static void stopPolling() {
    _pollTimer?.cancel();
    _pollTimer = null;
  }

  static Future<void> _fetchAndShowNotifications() async {
    try {
      // The backend returns a plain JSON array of notifications.
      final response = await DioClient.instance.get<List<dynamic>>(
        '/api/notifications',
        queryParameters: {'unread': true},
      );
      final items = (response.data ?? []) as List<dynamic>;
      for (final item in items) {
        final map = item as Map<String, dynamic>;
        final id = map['id']?.toString().hashCode.abs() ?? 0;
        final title = map['title']?.toString() ?? 'THE CURE';
        final body = map['message']?.toString() ?? '';
        await showNotification(id, title, body);
      }
    } catch (_) {
      // Silently ignore polling errors
    }
  }
}
