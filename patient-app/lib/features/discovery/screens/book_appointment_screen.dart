import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../providers/discovery_provider.dart';
import '../../appointments/providers/appointment_provider.dart';
import '../../../app/theme.dart';
import '../../../shared/widgets/app_button.dart';

class BookAppointmentScreen extends ConsumerStatefulWidget {
  final String? initialHospitalId;
  final String? initialDoctorId;

  const BookAppointmentScreen({
    super.key,
    this.initialHospitalId,
    this.initialDoctorId,
  });

  @override
  ConsumerState<BookAppointmentScreen> createState() =>
      _BookAppointmentScreenState();
}

class _BookAppointmentScreenState extends ConsumerState<BookAppointmentScreen> {
  String? _selectedHospitalId;
  String? _selectedDoctorId;
  DateTime _selectedDate = DateTime.now().add(const Duration(days: 1));
  List<BookableSlot> _slots = [];
  BookableSlot? _selectedSlot;
  bool _loadingSlots = false;
  bool _submitting = false;
  final _reasonCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _selectedHospitalId =
        widget.initialHospitalId?.isNotEmpty == true ? widget.initialHospitalId : null;
    _selectedDoctorId =
        widget.initialDoctorId?.isNotEmpty == true ? widget.initialDoctorId : null;
    Future.microtask(() async {
      await ref.read(discoveryProvider.notifier).fetchAll();
      if (_selectedDoctorId != null) {
        await _loadSlots();
      }
    });
  }

  @override
  void dispose() {
    _reasonCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadSlots() async {
    if (_selectedDoctorId == null) return;
    setState(() {
      _loadingSlots = true;
      _selectedSlot = null;
    });
    try {
      final dateStr = DateFormat('yyyy-MM-dd').format(_selectedDate);
      final res = await ref
          .read(discoveryProvider.notifier)
          .fetchSlots(_selectedDoctorId!, dateStr);
      if (mounted) setState(() => _slots = res);
    } catch (_) {
      if (mounted) setState(() => _slots = []);
    } finally {
      if (mounted) setState(() => _loadingSlots = false);
    }
  }

  Future<void> _confirmBooking() async {
    final state = ref.read(discoveryProvider);
    final doctor = state.doctors.where((d) => d.id == _selectedDoctorId).firstOrNull;
    if (doctor == null || _selectedSlot == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select a doctor and an available time slot.')),
      );
      return;
    }

    setState(() => _submitting = true);
    try {
      await ref.read(discoveryProvider.notifier).bookAppointment(
        doctorUserId: doctor.userId,
        hospitalId: doctor.hospitalId ?? _selectedHospitalId ?? '',
        scheduledAtIso: _selectedSlot!.iso,
        reason: _reasonCtrl.text.trim().isEmpty
            ? 'General Consultation'
            : _reasonCtrl.text.trim(),
      );
      await ref.read(appointmentProvider.notifier).fetchAppointments();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Appointment requested! Hospital has been notified.'),
          backgroundColor: Color(0xFF0D9488),
        ),
      );
      context.pop();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString()),
          backgroundColor: const Color(0xFFDC2626),
        ),
      );
      await _loadSlots();
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(discoveryProvider);
    final hospitalDoctors = _selectedHospitalId == null
        ? state.doctors
        : state.doctors.where((d) => d.hospitalId == _selectedHospitalId).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Book Appointment')),
      body: state.isLoading && state.hospitals.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    '1. Select Hospital',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    value: state.hospitals.any((h) => h.id == _selectedHospitalId)
                        ? _selectedHospitalId
                        : null,
                    decoration: const InputDecoration(hintText: 'Choose a hospital'),
                    items: state.hospitals
                        .map((h) => DropdownMenuItem(value: h.id, child: Text(h.name)))
                        .toList(),
                    onChanged: (val) {
                      setState(() {
                        _selectedHospitalId = val;
                        _selectedDoctorId = null;
                        _slots = [];
                        _selectedSlot = null;
                      });
                    },
                  ),
                  const SizedBox(height: 18),
                  const Text(
                    '2. Select Active Doctor',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                  ),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    value: hospitalDoctors.any((d) => d.id == _selectedDoctorId)
                        ? _selectedDoctorId
                        : null,
                    decoration: const InputDecoration(hintText: 'Choose a doctor'),
                    items: hospitalDoctors
                        .map(
                          (d) => DropdownMenuItem(
                            value: d.id,
                            child: Text('${d.fullName} (${d.specialisation})'),
                          ),
                        )
                        .toList(),
                    onChanged: (val) {
                      setState(() {
                        _selectedDoctorId = val;
                        final doc = hospitalDoctors.where((d) => d.id == val).firstOrNull;
                        if (doc?.hospitalId != null) {
                          _selectedHospitalId = doc!.hospitalId;
                        }
                      });
                      _loadSlots();
                    },
                  ),
                  const SizedBox(height: 18),
                  const Text(
                    '3. Choose Date',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                  ),
                  const SizedBox(height: 8),
                  InkWell(
                    onTap: () async {
                      final picked = await showDatePicker(
                        context: context,
                        initialDate: _selectedDate,
                        firstDate: DateTime.now(),
                        lastDate: DateTime.now().add(const Duration(days: 60)),
                      );
                      if (picked != null) {
                        setState(() => _selectedDate = picked);
                        _loadSlots();
                      }
                    },
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppTheme.border),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.calendar_today, size: 18, color: AppTheme.medicalBlue),
                          const SizedBox(width: 10),
                          Text(
                            DateFormat('EEEE, dd MMM yyyy').format(_selectedDate),
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 18),
                  const Text(
                    '4. Available Time Slots',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                  ),
                  const SizedBox(height: 8),
                  if (_selectedDoctorId == null)
                    const Text(
                      'Select a doctor to view available slots.',
                      style: TextStyle(color: AppTheme.textSecondary, fontSize: 13),
                    )
                  else if (_loadingSlots)
                    const Center(child: Padding(
                      padding: EdgeInsets.all(12),
                      child: CircularProgressIndicator(),
                    ))
                  else if (_slots.isEmpty)
                    const Text(
                      'No slots available on this date. Please try another weekday.',
                      style: TextStyle(color: AppTheme.textSecondary, fontSize: 13),
                    )
                  else
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: _slots.map((slot) {
                        final isSelected = _selectedSlot?.time == slot.time;
                        return ChoiceChip(
                          label: Text(slot.time),
                          selected: isSelected,
                          onSelected: slot.available
                              ? (_) => setState(() => _selectedSlot = slot)
                              : null,
                          selectedColor: AppTheme.medicalBlue,
                          labelStyle: TextStyle(
                            color: !slot.available
                                ? Colors.grey
                                : isSelected
                                ? Colors.white
                                : AppTheme.textPrimary,
                          ),
                        );
                      }).toList(),
                    ),
                  const SizedBox(height: 18),
                  const Text(
                    '5. Reason for Visit',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                  ),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _reasonCtrl,
                    maxLines: 3,
                    decoration: const InputDecoration(
                      hintText: 'Briefly describe your symptoms or check-up reason…',
                    ),
                  ),
                  const SizedBox(height: 24),
                  AppButton(
                    label: 'Confirm Appointment',
                    onPressed: _confirmBooking,
                    isLoading: _submitting,
                  ),
                ],
              ),
            ),
    );
  }
}
