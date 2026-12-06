import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../features/auth/providers/auth_provider.dart';
import '../features/auth/screens/splash_screen.dart';
import '../features/auth/screens/login_screen.dart';
import '../features/auth/screens/register_screen.dart';
import '../features/journey/screens/home_screen.dart';
import '../features/journey/screens/records_screen.dart';
import '../features/symptoms/screens/symptom_report_screen.dart';
import '../features/symptoms/screens/symptom_history_screen.dart';
import '../features/discovery/screens/hospitals_screen.dart';
import '../features/discovery/screens/doctors_screen.dart';
import '../features/discovery/screens/book_appointment_screen.dart';
import '../features/appointments/screens/appointments_screen.dart';
import '../features/appointments/screens/appointment_detail_screen.dart';
import '../features/prescriptions/screens/prescriptions_screen.dart';
import '../features/prescriptions/screens/prescription_upload_screen.dart';
import '../features/prescriptions/screens/prescription_detail_screen.dart';
import '../features/medications/screens/medications_screen.dart';
import '../features/medications/screens/medication_detail_screen.dart';
import '../features/insurance/screens/insurance_screen.dart';
import '../features/insurance/screens/claim_detail_screen.dart';
import '../features/profile/screens/profile_screen.dart';
import '../shared/widgets/main_shell.dart';

final _publicPaths = {'/login', '/register', '/'};
final _rootNavigatorKey = GlobalKey<NavigatorState>();

final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    navigatorKey: _rootNavigatorKey,
    initialLocation: '/',
    redirect: (context, state) {
      final authState = ref.read(authProvider);
      final location = state.matchedLocation;
      if (_publicPaths.contains(location)) return null;
      if (!authState.isAuthenticated) return '/login';
      return null;
    },
    routes: [
      GoRoute(
        path: '/',
        builder: (context, state) => const SplashScreen(),
      ),
      GoRoute(
        path: '/login',
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: '/register',
        builder: (context, state) => const RegisterScreen(),
      ),

      // Persistent 4-tab bottom navigation shell
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) =>
            MainShell(navigationShell: navigationShell),
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, state) => const HomeScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/appointments',
                builder: (context, state) => const AppointmentsScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/records',
                builder: (context, state) => const RecordsScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/profile',
                builder: (context, state) => const ProfileScreen(),
              ),
            ],
          ),
        ],
      ),

      // Pushed detail & feature routes (Back always returns to previous screen)
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/symptoms/new',
        builder: (context, state) => const SymptomReportScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/symptoms/history',
        builder: (context, state) => const SymptomHistoryScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/hospitals',
        builder: (context, state) => const HospitalsScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/doctors',
        builder: (context, state) => DoctorsScreen(
          initialHospitalId: state.uri.queryParameters['hospitalId'],
          initialSpecialisation: state.uri.queryParameters['specialisation'],
        ),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/book-appointment',
        builder: (context, state) => BookAppointmentScreen(
          initialHospitalId: state.uri.queryParameters['hospitalId'],
          initialDoctorId: state.uri.queryParameters['doctorId'],
        ),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/appointments/:id',
        builder: (context, state) => AppointmentDetailScreen(
          appointmentId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/prescriptions',
        builder: (context, state) => const PrescriptionsScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/prescriptions/upload',
        builder: (context, state) => const PrescriptionUploadScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/prescriptions/:id',
        builder: (context, state) => PrescriptionDetailScreen(
          prescriptionId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/medications',
        builder: (context, state) => const MedicationsScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/medications/:id',
        builder: (context, state) => MedicationDetailScreen(
          scheduleId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/insurance',
        builder: (context, state) => const InsuranceScreen(),
      ),
      GoRoute(
        parentNavigatorKey: _rootNavigatorKey,
        path: '/insurance/claims/:id',
        builder: (context, state) => ClaimDetailScreen(
          claimId: state.pathParameters['id']!,
        ),
      ),
    ],
  );
});
