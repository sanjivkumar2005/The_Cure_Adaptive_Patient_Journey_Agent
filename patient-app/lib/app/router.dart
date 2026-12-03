import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../features/auth/providers/auth_provider.dart';
import '../features/auth/screens/splash_screen.dart';
import '../features/auth/screens/login_screen.dart';
import '../features/auth/screens/register_screen.dart';
import '../features/journey/screens/home_screen.dart';
import '../features/symptoms/screens/symptom_report_screen.dart';
import '../features/symptoms/screens/symptom_history_screen.dart';
import '../features/appointments/screens/appointments_screen.dart';
import '../features/appointments/screens/appointment_detail_screen.dart';
import '../features/prescriptions/screens/prescriptions_screen.dart';
import '../features/prescriptions/screens/prescription_detail_screen.dart';
import '../features/medications/screens/medications_screen.dart';
import '../features/medications/screens/medication_detail_screen.dart';
import '../features/insurance/screens/insurance_screen.dart';
import '../features/insurance/screens/claim_detail_screen.dart';
import '../features/profile/screens/profile_screen.dart';

final _publicPaths = {'/login', '/register', '/'};

final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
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
      GoRoute(
        path: '/home',
        builder: (context, state) => const HomeScreen(),
      ),
      GoRoute(
        path: '/symptoms/new',
        builder: (context, state) => const SymptomReportScreen(),
      ),
      GoRoute(
        path: '/symptoms/history',
        builder: (context, state) => const SymptomHistoryScreen(),
      ),
      GoRoute(
        path: '/appointments',
        builder: (context, state) => const AppointmentsScreen(),
      ),
      GoRoute(
        path: '/appointments/:id',
        builder: (context, state) => AppointmentDetailScreen(
          appointmentId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        path: '/prescriptions',
        builder: (context, state) => const PrescriptionsScreen(),
      ),
      GoRoute(
        path: '/prescriptions/:id',
        builder: (context, state) => PrescriptionDetailScreen(
          prescriptionId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        path: '/medications',
        builder: (context, state) => const MedicationsScreen(),
      ),
      GoRoute(
        path: '/medications/:id',
        builder: (context, state) => MedicationDetailScreen(
          scheduleId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        path: '/insurance',
        builder: (context, state) => const InsuranceScreen(),
      ),
      GoRoute(
        path: '/insurance/claims/:id',
        builder: (context, state) => ClaimDetailScreen(
          claimId: state.pathParameters['id']!,
        ),
      ),
      GoRoute(
        path: '/profile',
        builder: (context, state) => const ProfileScreen(),
      ),
    ],
  );
});
