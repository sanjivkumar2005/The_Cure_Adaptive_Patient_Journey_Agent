import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../providers/discovery_provider.dart';
import '../../../app/theme.dart';
import '../../../shared/widgets/empty_state_view.dart';
import '../../../shared/widgets/error_view.dart';

class DoctorsScreen extends ConsumerStatefulWidget {
  final String? initialHospitalId;
  final String? initialSpecialisation;

  const DoctorsScreen({
    super.key,
    this.initialHospitalId,
    this.initialSpecialisation,
  });

  @override
  ConsumerState<DoctorsScreen> createState() => _DoctorsScreenState();
}

class _DoctorsScreenState extends ConsumerState<DoctorsScreen> {
  final _searchCtrl = TextEditingController();
  late String _selectedSpec;

  @override
  void initState() {
    super.initState();
    _selectedSpec = widget.initialSpecialisation ?? 'All';
    Future.microtask(
      () => ref.read(discoveryProvider.notifier).fetchAll(
        hospitalId: widget.initialHospitalId,
      ),
    );
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(discoveryProvider);
    final specs = [
      'All',
      ...{for (final d in state.doctors) d.specialisation},
    ];

    final filtered = state.doctors.where((d) {
      if (widget.initialHospitalId != null &&
          d.hospitalId != widget.initialHospitalId) {
        return false;
      }
      if (_selectedSpec != 'All' &&
          d.specialisation.toLowerCase() != _selectedSpec.toLowerCase()) {
        return false;
      }
      final q = _searchCtrl.text.trim().toLowerCase();
      if (q.isEmpty) return true;
      return d.fullName.toLowerCase().contains(q) ||
          d.specialisation.toLowerCase().contains(q) ||
          (d.hospitalName ?? '').toLowerCase().contains(q);
    }).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Find Doctors')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _searchCtrl,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(
                hintText: 'Search doctors, specialties, hospitals…',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _searchCtrl.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchCtrl.clear();
                          setState(() {});
                        },
                      )
                    : null,
              ),
            ),
          ),
          if (specs.length > 1)
            SizedBox(
              height: 42,
              child: ListView.separated(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                scrollDirection: Axis.horizontal,
                itemBuilder: (_, i) {
                  final s = specs[i];
                  return ChoiceChip(
                    label: Text(s),
                    selected: s == _selectedSpec,
                    onSelected: (_) => setState(() => _selectedSpec = s),
                  );
                },
                separatorBuilder: (_, __) => const SizedBox(width: 8),
                itemCount: specs.length,
              ),
            ),
          const SizedBox(height: 8),
          Expanded(
            child: state.isLoading
                ? const Center(child: CircularProgressIndicator())
                : state.error != null
                ? ErrorView(
                  message: state.error!,
                  onRetry: () => ref.read(discoveryProvider.notifier).fetchAll(),
                )
                : filtered.isEmpty
                ? const EmptyStateView(
                  message: 'No active doctors match your filter.',
                  icon: Icons.medical_information_outlined,
                )
                : RefreshIndicator(
                  onRefresh: () => ref.read(discoveryProvider.notifier).fetchAll(),
                  child: ListView.builder(
                    padding: const EdgeInsets.all(16),
                    itemCount: filtered.length,
                    itemBuilder: (_, i) {
                      final d = filtered[i];
                      return Card(
                        margin: const EdgeInsets.only(bottom: 12),
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  CircleAvatar(
                                    radius: 24,
                                    backgroundColor: AppTheme.softBlue,
                                    child: const Icon(
                                      Icons.person_outline,
                                      color: AppTheme.medicalBlue,
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          d.fullName,
                                          style: const TextStyle(
                                            fontWeight: FontWeight.bold,
                                            fontSize: 15,
                                          ),
                                        ),
                                        Text(
                                          '${d.specialisation} • ${d.experienceYears} yrs exp',
                                          style: const TextStyle(
                                            fontSize: 12,
                                            color: AppTheme.medicalBlue,
                                            fontWeight: FontWeight.w600,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  if (d.consultationFee != null)
                                    Text(
                                      '₹${d.consultationFee!.toStringAsFixed(0)}',
                                      style: const TextStyle(
                                        fontWeight: FontWeight.bold,
                                        fontSize: 15,
                                        color: AppTheme.medicalTeal,
                                      ),
                                    ),
                                ],
                              ),
                              const SizedBox(height: 10),
                              if (d.qualification != null)
                                Text(
                                  d.qualification!,
                                  style: const TextStyle(
                                    fontSize: 12,
                                    color: AppTheme.textSecondary,
                                  ),
                                ),
                              if (d.hospitalName != null)
                                Padding(
                                  padding: const EdgeInsets.only(top: 4),
                                  child: Row(
                                    children: [
                                      const Icon(
                                        Icons.local_hospital_outlined,
                                        size: 14,
                                        color: AppTheme.textSecondary,
                                      ),
                                      const SizedBox(width: 4),
                                      Expanded(
                                        child: Text(
                                          '${d.hospitalName}${d.hospitalCity != null ? ' (${d.hospitalCity})' : ''}',
                                          style: const TextStyle(
                                            fontSize: 12,
                                            color: AppTheme.textSecondary,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              const SizedBox(height: 12),
                              SizedBox(
                                width: double.infinity,
                                child: ElevatedButton.icon(
                                  onPressed: () => context.push(
                                    '/book-appointment?hospitalId=${d.hospitalId ?? ''}&doctorId=${d.id}',
                                  ),
                                  icon: const Icon(Icons.calendar_month, size: 18),
                                  label: const Text('Book Appointment'),
                                ),
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ),
          ),
        ],
      ),
    );
  }
}
