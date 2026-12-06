import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../providers/symptom_provider.dart';
import '../widgets/voice_input_widget.dart';
import '../../../shared/widgets/app_button.dart';
import '../../../app/theme.dart';

class SymptomReportScreen extends ConsumerStatefulWidget {
  const SymptomReportScreen({super.key});

  @override
  ConsumerState<SymptomReportScreen> createState() =>
      _SymptomReportScreenState();
}

class _SymptomReportScreenState extends ConsumerState<SymptomReportScreen> {
  final _descriptionController = TextEditingController();
  final List<String> _suggestions = [
    'Fever',
    'Headache',
    'Cough',
    'Chest Pain',
    'Shortness of Breath',
    'Skin Rash',
    'Joint Pain',
    'Sore Throat',
    'Dizziness',
  ];
  final Set<String> _selectedChips = {};
  String _duration = '1-2 days';
  int _severity = 5;
  String _localeId = 'en_IN';
  bool _voiceUsed = false;
  String? _validationError;
  SymptomAnalysis? _result;

  @override
  void dispose() {
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final typed = _descriptionController.text.trim();
    final combined = [
      if (_selectedChips.isNotEmpty) _selectedChips.join(', '),
      if (typed.isNotEmpty) typed,
    ].join('. ');

    if (combined.isEmpty) {
      setState(
        () => _validationError = 'Please select or describe your symptoms.',
      );
      return;
    }
    setState(() => _validationError = null);

    final analysis = await ref
        .read(symptomProvider.notifier)
        .submitSymptom(
          description: combined,
          severity: _severity,
          duration: _duration,
          selectedSymptoms: _selectedChips.toList(),
          language: _localeId,
          voiceUsed: _voiceUsed,
        );

    if (!mounted) return;

    if (analysis != null) {
      setState(() => _result = analysis);
    } else {
      final error = ref.read(symptomProvider).error;
      if (error != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(error), backgroundColor: const Color(0xFFDC2626)),
        );
      }
    }
  }

  Color _urgencyColor(String level) {
    switch (level.toLowerCase()) {
      case 'high':
      case 'critical':
        return const Color(0xFFEF4444);
      case 'medium':
        return const Color(0xFFF59E0B);
      default:
        return const Color(0xFF10B981);
    }
  }

  @override
  Widget build(BuildContext context) {
    final symptomState = ref.watch(symptomProvider);

    if (_result != null) {
      return _ResultScreen(
        analysis: _result!,
        urgencyColor: _urgencyColor(_result!.urgencyLevel),
        onBack: () => setState(() => _result = null),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('AI Symptom Checker'),
        actions: [
          IconButton(
            icon: const Icon(Icons.history),
            tooltip: 'Symptom History',
            onPressed: () => context.push('/symptoms/history'),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFEFF6FF),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFFBFDBFE)),
              ),
              child: const Row(
                children: [
                  Icon(Icons.info_outline, color: AppTheme.deepBlue, size: 18),
                  SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'For severe chest pain, breathing trouble, or fainting, seek emergency care immediately.',
                      style: TextStyle(fontSize: 12, color: AppTheme.deepBlue),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            VoiceInputWidget(
              selectedLocale: _localeId,
              onLanguageChanged: (locale) => setState(() => _localeId = locale),
              onTranscription: (text) {
                setState(() {
                  final prev = _descriptionController.text.trim();
                  _descriptionController.text = prev.isEmpty ? text : '$prev $text';
                  _voiceUsed = true;
                });
              },
            ),
            const SizedBox(height: 18),
            const Text(
              'Common Symptoms (Optional)',
              style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 6,
              children: _suggestions.map((s) {
                final selected = _selectedChips.contains(s);
                return FilterChip(
                  label: Text(s),
                  selected: selected,
                  onSelected: (val) {
                    setState(() {
                      if (val) {
                        _selectedChips.add(s);
                      } else {
                        _selectedChips.remove(s);
                      }
                    });
                  },
                );
              }).toList(),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _descriptionController,
              maxLines: 4,
              onChanged: (_) {
                if (_validationError != null) {
                  setState(() => _validationError = null);
                }
              },
              decoration: InputDecoration(
                labelText: _localeId.startsWith('ta')
                    ? 'உங்கள் அறிகுறிகளை விவரிக்கவும் (Tamil / English)'
                    : 'Describe your symptoms',
                hintText: _localeId.startsWith('ta')
                    ? 'எ.கா: இரண்டு நாட்களாக காய்ச்சல் மற்றும் தலைவலி...'
                    : 'E.g. Fever and body ache since yesterday...',
                errorText: _validationError,
                alignLabelWithHint: true,
              ),
            ),
            const SizedBox(height: 16),
            DropdownButtonFormField<String>(
              value: _duration,
              decoration: const InputDecoration(labelText: 'Duration'),
              items: const [
                DropdownMenuItem(value: 'Today', child: Text('Started Today')),
                DropdownMenuItem(value: '1-2 days', child: Text('1 - 2 Days')),
                DropdownMenuItem(value: '3-7 days', child: Text('3 - 7 Days')),
                DropdownMenuItem(value: '1-2 weeks', child: Text('1 - 2 Weeks')),
                DropdownMenuItem(value: 'Over 2 weeks', child: Text('Over 2 Weeks')),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _duration = v);
              },
            ),
            const SizedBox(height: 18),
            Text(
              'Severity: $_severity / 10',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            Row(
              children: [
                const Text('Mild', style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
                Expanded(
                  child: Slider(
                    value: _severity.toDouble(),
                    min: 1,
                    max: 10,
                    divisions: 9,
                    label: _severity.toString(),
                    onChanged: (v) => setState(() => _severity = v.round()),
                  ),
                ),
                const Text('Severe', style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
              ],
            ),
            const SizedBox(height: 20),
            AppButton(
              label: 'Analyze Symptoms',
              onPressed: _submit,
              isLoading: symptomState.isSubmitting,
            ),
          ],
        ),
      ),
    );
  }
}

class _ResultScreen extends StatelessWidget {
  final SymptomAnalysis analysis;
  final Color urgencyColor;
  final VoidCallback onBack;

  const _ResultScreen({
    required this.analysis,
    required this.urgencyColor,
    required this.onBack,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Preliminary Triage'),
        leading: BackButton(onPressed: onBack),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (analysis.emergencyWarning ||
                analysis.urgencyLevel.toLowerCase() == 'critical')
              Container(
                margin: const EdgeInsets.only(bottom: 16),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: const Color(0xFFFEF2F2),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFFCA5A5)),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.emergency, color: Color(0xFFDC2626)),
                    SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'Urgent Warning: Seek emergency medical care immediately. Do not delay care.',
                        style: TextStyle(
                          color: Color(0xFF991B1B),
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: urgencyColor.withOpacity(0.12),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    'Urgency: ${analysis.urgencyLevel.toUpperCase()}',
                    style: TextStyle(
                      color: urgencyColor,
                      fontWeight: FontWeight.bold,
                      fontSize: 12,
                    ),
                  ),
                ),
                if (analysis.recommendedSpecialty != null) ...[
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(
                      color: AppTheme.softBlue,
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      analysis.recommendedSpecialty!,
                      style: const TextStyle(
                        color: AppTheme.deepBlue,
                        fontWeight: FontWeight.w600,
                        fontSize: 12,
                      ),
                    ),
                  ),
                ],
              ],
            ),
            const SizedBox(height: 16),
            const Text(
              'Guidance (Not a Medical Diagnosis)',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
            ),
            const SizedBox(height: 8),
            Text(
              analysis.assessmentText.isNotEmpty
                  ? analysis.assessmentText
                  : 'Your symptoms have been recorded.',
              style: const TextStyle(fontSize: 14, height: 1.45),
            ),
            if (analysis.recommendedActions.isNotEmpty) ...[
              const SizedBox(height: 18),
              const Text(
                'Suggested Next Steps',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
              ),
              const SizedBox(height: 8),
              ...analysis.recommendedActions.map(
                (action) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.check_circle_outline, size: 18, color: AppTheme.medicalBlue),
                      const SizedBox(width: 8),
                      Expanded(child: Text(action)),
                    ],
                  ),
                ),
              ),
            ],
            if (analysis.recommendedDoctors.isNotEmpty) ...[
              const SizedBox(height: 18),
              const Text(
                'Recommended Specialists',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
              ),
              const SizedBox(height: 8),
              ...analysis.recommendedDoctors.map((doc) => Card(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: ListTile(
                      leading: const CircleAvatar(
                        backgroundColor: AppTheme.softBlue,
                        child: Icon(Icons.person, color: AppTheme.medicalBlue),
                      ),
                      title: Text(doc['full_name']?.toString() ?? 'Doctor'),
                      subtitle: Text(
                        '${doc['specialisation'] ?? ''} • ${doc['hospital_name'] ?? ''}',
                      ),
                      trailing: ElevatedButton(
                        onPressed: () => context.push(
                          '/book-appointment?hospitalId=${doc['hospital_id'] ?? ''}&doctorId=${doc['id'] ?? ''}',
                        ),
                        child: const Text('Book'),
                      ),
                    ),
                  )),
            ],
            const SizedBox(height: 20),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton(
                onPressed: () => context.push(
                  '/doctors${analysis.recommendedSpecialty != null ? '?specialisation=${Uri.encodeComponent(analysis.recommendedSpecialty!)}' : ''}',
                ),
                child: const Text('Browse All Matching Doctors'),
              ),
            ),
            const SizedBox(height: 10),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: onBack,
                child: const Text('Report Another Symptom'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
