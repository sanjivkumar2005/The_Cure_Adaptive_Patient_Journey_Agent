// API Configuration
// Override at build/run time via: --dart-define=API_URL=http://192.168.x.x:8000
const String kApiBaseUrl = String.fromEnvironment(
  'API_URL',
  defaultValue: 'http://192.168.0.101:8000',
);

// Route name constants
const String kRouteSplash = '/';
const String kRouteLogin = '/login';
const String kRouteRegister = '/register';
const String kRouteHome = '/home';
const String kRouteSymptomsNew = '/symptoms/new';
const String kRouteSymptomsHistory = '/symptoms/history';
const String kRouteHospitals = '/hospitals';
const String kRouteDoctors = '/doctors';
const String kRouteBookAppointment = '/book-appointment';
const String kRouteAppointments = '/appointments';
const String kRouteAppointmentDetail = '/appointments/:id';
const String kRouteRecords = '/records';
const String kRoutePrescriptions = '/prescriptions';
const String kRoutePrescriptionUpload = '/prescriptions/upload';
const String kRoutePrescriptionDetail = '/prescriptions/:id';
const String kRouteMedications = '/medications';
const String kRouteMedicationDetail = '/medications/:id';
const String kRouteInsurance = '/insurance';
const String kRouteClaimDetail = '/insurance/claims/:id';
const String kRouteProfile = '/profile';
