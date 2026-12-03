import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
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
  final TextEditingController _allergyController = TextEditingController();
  List<String> _allergies = [];
  bool _isSaving = false;

  @override
  void initState() {
    super.initState();
    final user = ref.read(authProvider).user;
    _nameController = TextEditingController(text: user?.name ?? '');
    _phoneController = TextEditingController(text: user?.phone ?? '');
    _allergies = List.from(user?.allergies ?? []);
  }

  @override
  void dispose() {
    _nameController.dispose();
    _phoneController.dispose();
    _allergyController.dispose();
    super.dispose();
  }

  Future<void> _saveProfile() async {
    setState(() => _isSaving = true);
    try {
      final repo = AuthRepository();
      await repo.updateProfile(
        name: _nameController.text.trim(),
        phone: _phoneController.text.trim(),
        allergies: _allergies,
      );
      await ref.read(authProvider.notifier).refreshUser();
      setState(() {
        _isEditing = false;
        _isSaving = false;
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Profile updated.')),
        );
      }
    } catch (e) {
      setState(() => _isSaving = false);
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(e.toString())));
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
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Profile'),
        actions: [
          if (!_isEditing)
            TextButton(
              onPressed: () => setState(() => _isEditing = true),
              child: const Text('Edit'),
            )
          else
            TextButton(
              onPressed: () => setState(() {
                _isEditing = false;
                _nameController.text = user.name;
                _phoneController.text = user.phone ?? '';
                _allergies = List.from(user.allergies);
              }),
              child: const Text('Cancel'),
            ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Avatar and name
            Center(
              child: Column(
                children: [
                  CircleAvatar(
                    radius: 36,
                    backgroundColor: AppTheme.medicalBlue.withOpacity(0.12),
                    child: Text(
                      user.name.isNotEmpty ? user.name[0].toUpperCase() : '?',
                      style: TextStyle(
                        fontSize: 28,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.medicalBlue,
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                  if (!_isEditing)
                    Text(
                      user.name,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // Info section
            if (_isEditing) ...[
              TextFormField(
                controller: _nameController,
                decoration: const InputDecoration(labelText: 'Full Name'),
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _phoneController,
                decoration: const InputDecoration(labelText: 'Phone Number'),
                keyboardType: TextInputType.phone,
              ),
              const SizedBox(height: 12),
              // Allergy chips editor
              Text(
                'Allergies',
                style: Theme.of(context).textTheme.labelMedium?.copyWith(
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                children: [
                  ..._allergies.map(
                    (a) => Chip(
                      label: Text(a),
                      onDeleted: () {
                        setState(() => _allergies.remove(a));
                      },
                    ),
                  ),
                ],
              ),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _allergyController,
                      decoration: const InputDecoration(
                        hintText: 'Add allergy',
                      ),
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
              AppButton(
                label: 'Save Changes',
                onPressed: _saveProfile,
                isLoading: _isSaving,
              ),
            ] else ...[
              _ProfileSection(
                children: [
                  _ProfileRow(label: 'Email', value: user.email),
                  if (user.phone != null)
                    _ProfileRow(label: 'Phone', value: user.phone!),
                  if (user.dateOfBirth != null)
                    _ProfileRow(
                      label: 'Date of Birth',
                      value: (() {
                        final d = DateTime.tryParse(user.dateOfBirth!);
                        return d != null
                            ? DateFormat('dd MMM yyyy').format(d)
                            : user.dateOfBirth!;
                      })(),
                    ),
                  if (user.gender != null)
                    _ProfileRow(label: 'Gender', value: user.gender!),
                  if (user.bloodType != null)
                    _ProfileRow(
                      label: 'Blood Type',
                      value: user.bloodType!,
                    ),
                ],
              ),
              if (user.allergies.isNotEmpty) ...[
                const SizedBox(height: 16),
                Text(
                  'Allergies',
                  style: Theme.of(context).textTheme.labelMedium?.copyWith(
                    color: AppTheme.textSecondary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  children: user.allergies
                      .map(
                        (a) => Chip(
                          label: Text(a),
                          backgroundColor: const Color(0xFFFEF3C7),
                          labelStyle: const TextStyle(
                            color: Color(0xFFB45309),
                            fontSize: 12,
                          ),
                        ),
                      )
                      .toList(),
                ),
              ],
            ],

            const SizedBox(height: 32),
            AppButton(
              label: 'Log Out',
              onPressed: _logout,
              outlined: true,
            ),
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
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: const Color(0xFFE2E8F0)),
      ),
      child: Column(
        children: children
            .expand(
              (w) => [
                w,
                if (w != children.last) const Divider(height: 16),
              ],
            )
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
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
            color: AppTheme.textSecondary,
          ),
        ),
        Flexible(
          child: Text(
            value,
            textAlign: TextAlign.end,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              fontWeight: FontWeight.w600,
              color: AppTheme.textPrimary,
            ),
          ),
        ),
      ],
    );
  }
}
