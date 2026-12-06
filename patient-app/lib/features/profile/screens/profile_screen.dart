import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:intl/intl.dart';
import '../../auth/providers/auth_provider.dart';
import '../../auth/repositories/auth_repository.dart';
import '../../../shared/widgets/app_button.dart';
import '../../../app/theme.dart';

class ProfileScreen extends ConsumerStatefulWidget {
  const ProfileScreen({super.key});

  @override
  ConsumerState<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends ConsumerState<ProfileScreen> {
  bool _isEditing = false;
  late TextEditingController _nameController;
  late TextEditingController _phoneController;
  late TextEditingController _addressController;
  late TextEditingController _bloodTypeController;
  late TextEditingController _ecNameController;
  late TextEditingController _ecPhoneController;
  late TextEditingController _historyController;
  final TextEditingController _allergyController = TextEditingController();
  List<String> _allergies = [];
  String _preferredLanguage = 'en';
  bool _isSaving = false;

  @override
  void initState() {
    super.initState();
    final user = ref.read(authProvider).user;
    _nameController = TextEditingController(text: user?.name ?? '');
    _phoneController = TextEditingController(text: user?.phone ?? '');
    _addressController = TextEditingController(text: user?.address ?? '');
    _bloodTypeController = TextEditingController(text: user?.bloodType ?? '');
    _ecNameController = TextEditingController(text: user?.emergencyContactName ?? '');
    _ecPhoneController = TextEditingController(text: user?.emergencyContactPhone ?? '');
    _historyController = TextEditingController(text: user?.medicalHistory ?? '');
    _allergies = List.from(user?.allergies ?? []);
    _preferredLanguage = user?.preferredLanguage ?? 'en';
  }

  @override
  void dispose() {
    _nameController.dispose();
    _phoneController.dispose();
    _addressController.dispose();
    _bloodTypeController.dispose();
    _ecNameController.dispose();
    _ecPhoneController.dispose();
    _historyController.dispose();
    _allergyController.dispose();
    super.dispose();
  }

  Future<void> _uploadAvatar() async {
    final picked = await ImagePicker().pickImage(source: ImageSource.gallery, imageQuality: 80);
    if (picked == null) return;
    try {
      await AuthRepository().uploadAvatar(picked.path);
      await ref.read(authProvider.notifier).refreshUser();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Profile photo updated.')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString())),
        );
      }
    }
  }

  Future<void> _saveProfile() async {
    setState(() => _isSaving = true);
    try {
      await AuthRepository().updateProfile(
        name: _nameController.text.trim(),
        phone: _phoneController.text.trim(),
        address: _addressController.text.trim(),
        bloodType: _bloodTypeController.text.trim(),
        emergencyContactName: _ecNameController.text.trim(),
        emergencyContactPhone: _ecPhoneController.text.trim(),
        medicalHistory: _historyController.text.trim(),
        allergies: _allergies,
        preferredLanguage: _preferredLanguage,
      );
      await ref.read(authProvider.notifier).refreshUser();
      setState(() {
        _isEditing = false;
        _isSaving = false;
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Profile saved successfully.'),
            backgroundColor: Color(0xFF0D9488),
          ),
        );
      }
    } catch (e) {
      setState(() => _isSaving = false);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString()), backgroundColor: const Color(0xFFDC2626)),
        );
      }
    }
  }

  Future<void> _logout() async {
    await ref.read(authProvider.notifier).logout();
    if (mounted) {
      context.go('/login');
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = ref.watch(authProvider).user;
    if (user == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Profile'),
        actions: [
          if (!_isEditing)
            TextButton(
              onPressed: () => setState(() => _isEditing = true),
              child: const Text('Edit'),
            )
          else
            TextButton(
              onPressed: () => setState(() => _isEditing = false),
              child: const Text('Cancel'),
            ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Center(
              child: Column(
                children: [
                  Stack(
                    children: [
                      CircleAvatar(
                        radius: 40,
                        backgroundColor: AppTheme.softBlue,
                        child: Text(
                          user.name.isNotEmpty ? user.name[0].toUpperCase() : '?',
                          style: const TextStyle(
                            fontSize: 30,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.deepBlue,
                          ),
                        ),
                      ),
                      Positioned(
                        right: 0,
                        bottom: 0,
                        child: InkWell(
                          onTap: _uploadAvatar,
                          child: Container(
                            padding: const EdgeInsets.all(6),
                            decoration: const BoxDecoration(
                              color: AppTheme.medicalBlue,
                              shape: BoxShape.circle,
                            ),
                            child: const Icon(Icons.camera_alt, color: Colors.white, size: 14),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Text(
                    user.name,
                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
                  ),
                  if (user.patientNumber != null)
                    Text(
                      user.patientNumber!,
                      style: const TextStyle(fontSize: 12, color: AppTheme.medicalBlue),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            if (_isEditing) ...[
              TextFormField(controller: _nameController, decoration: const InputDecoration(labelText: 'Full Name')),
              const SizedBox(height: 12),
              TextFormField(controller: _phoneController, decoration: const InputDecoration(labelText: 'Phone Number')),
              const SizedBox(height: 12),
              TextFormField(controller: _bloodTypeController, decoration: const InputDecoration(labelText: 'Blood Type (e.g. O+)')),
              const SizedBox(height: 12),
              TextFormField(controller: _addressController, decoration: const InputDecoration(labelText: 'Address')),
              const SizedBox(height: 12),
              TextFormField(controller: _ecNameController, decoration: const InputDecoration(labelText: 'Emergency Contact Name')),
              const SizedBox(height: 12),
              TextFormField(controller: _ecPhoneController, decoration: const InputDecoration(labelText: 'Emergency Contact Phone')),
              const SizedBox(height: 12),
              TextFormField(
                controller: _historyController,
                maxLines: 3,
                decoration: const InputDecoration(labelText: 'Medical History'),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _preferredLanguage,
                decoration: const InputDecoration(labelText: 'Preferred Language'),
                items: const [
                  DropdownMenuItem(value: 'en', child: Text('English')),
                  DropdownMenuItem(value: 'ta', child: Text('தமிழ் (Tamil)')),
                ],
                onChanged: (v) {
                  if (v != null) setState(() => _preferredLanguage = v);
                },
              ),
              const SizedBox(height: 12),
              const Text('Allergies', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                children: _allergies
                    .map((a) => Chip(label: Text(a), onDeleted: () => setState(() => _allergies.remove(a))))
                    .toList(),
              ),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _allergyController,
                      decoration: const InputDecoration(hintText: 'Add allergy'),
                    ),
                  ),
                  TextButton(
                    onPressed: () {
                      final a = _allergyController.text.trim();
                      if (a.isNotEmpty) {
                        setState(() {
                          _allergies.add(a);
                          _allergyController.clear();
                        });
                      }
                    },
                    child: const Text('Add'),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              AppButton(label: 'Save Profile', onPressed: _saveProfile, isLoading: _isSaving),
            ] else ...[
              _ProfileSection(
                children: [
                  _ProfileRow(label: 'Email', value: user.email),
                  if (user.phone != null) _ProfileRow(label: 'Phone', value: user.phone!),
                  if (user.dateOfBirth != null)
                    _ProfileRow(
                      label: 'Date of Birth',
                      value: (() {
                        final d = DateTime.tryParse(user.dateOfBirth!);
                        return d != null ? DateFormat('dd MMM yyyy').format(d) : user.dateOfBirth!;
                      })(),
                    ),
                  if (user.gender != null) _ProfileRow(label: 'Gender', value: user.gender!),
                  if (user.bloodType != null) _ProfileRow(label: 'Blood Type', value: user.bloodType!),
                  if (user.address != null) _ProfileRow(label: 'Address', value: user.address!),
                  _ProfileRow(
                    label: 'Language',
                    value: user.preferredLanguage == 'ta' ? 'தமிழ் (Tamil)' : 'English',
                  ),
                ],
              ),
              const SizedBox(height: 14),
              if (user.medicalHistory != null && user.medicalHistory!.isNotEmpty)
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.history_edu, color: AppTheme.medicalBlue),
                    title: const Text('Medical History', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                    subtitle: Text(user.medicalHistory!),
                  ),
                ),
              if (user.allergies.isNotEmpty) ...[
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  children: user.allergies
                      .map((a) => Chip(label: Text(a), backgroundColor: const Color(0xFFFEF3C7)))
                      .toList(),
                ),
              ],
              const SizedBox(height: 14),
              Card(
                child: ListTile(
                  leading: const Icon(Icons.shield_outlined, color: AppTheme.medicalTeal),
                  title: const Text('Insurance & Claims'),
                  subtitle: const Text('View active policies and claim statuses'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => context.push('/insurance'),
                ),
              ),
            ],

            const SizedBox(height: 28),
            AppButton(label: 'Log Out', onPressed: _logout, outlined: true),
          ],
        ),
      ),
    );
  }
}

class _ProfileSection extends StatelessWidget {
  final List<Widget> children;

  const _ProfileSection({required this.children});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.border),
      ),
      child: Column(
        children: children
            .expand((w) => [w, if (w != children.last) const Divider(height: 16)])
            .toList(),
      ),
    );
  }
}

class _ProfileRow extends StatelessWidget {
  final String label;
  final String value;

  const _ProfileRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
          ),
        ),
      ],
    );
  }
}
