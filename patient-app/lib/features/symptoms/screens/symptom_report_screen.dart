import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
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
    final description = _descriptionController.text.trim();
    if (description.isEmpty) {
      setState(
        () => _validationError = 'Please describe your symptoms before submitting.',
      );
      return;
    }
    setState(() => _validationError = null);

    final analysis = await ref
        .read(symptomProvider.notifier)
        .submitSymptom(
          description: description,
          severity: _severity,
          language: _localeId,
          voiceUsed: _voiceUsed,
        );

    if (!mounted) return;

    if (analysis != null) {
      setState(() => _result = analysis);
    } else {
      final error = ref.read(symptomProvider).error;
      if (error != null) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(error)));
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
      appBar: AppBar(title: const Text('Report Symptoms')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'How are you feeling?',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              'Describe your symptoms in detail.',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: AppTheme.textSecondary,
              ),
            ),
            const SizedBox(height: 20),
            VoiceInputWidget(
              selectedLocale: _localeId,
              onLanguageChanged: (locale) {
                setState(() => _localeId = locale);
              },
              onTranscription: (text) {
                setState(() {
                  _descriptionController.text = text;
                  _voiceUsed = true;
                });
              },
            ),
            const SizedBox(height: 20),
            TextField(
              controller: _descriptionController,
              maxLines: 5,
              onChanged: (_) {
                if (_validationError != null) {
                  setState(() => _validationError = null);
                }
              },
              decoration: InputDecoration(
                labelText: 'Describe your symptoms',
                hintText: 'E.g. I have had a headache since morning...',
                errorText: _validationError,
                alignLabelWithHint: true,
              ),
            ),
            const SizedBox(height: 24),
            Text(
              'Severity: $_severity / 10',
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 4),
            Row(
              children: [
                Text(
                  'Mild',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: AppTheme.textSecondary,
                  ),
                ),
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
                Text(
                  'Severe',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: AppTheme.textSecondary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 28),
            AppButton(
              label: 'Submit',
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
        title: const Text('Assessment Result'),
        leading: BackButton(onPressed: onBack),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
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
                  fontSize: 13,
                ),
              ),
            ),
            const SizedBox(height: 20),
            Text(
              'Assessment',
              style: Theme.of(context).textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              analysis.assessmentText.isNotEmpty
                  ? analysis.assessmentText
                  : 'Your symptoms have been recorded.',
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: AppTheme.textPrimary,
              ),
            ),
            if (analysis.recommendedActions.isNotEmpty) ...[
              const SizedBox(height: 20),
              Text(
                'Recommended Actions',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w600,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 8),
              ...analysis.recommendedActions.map(
                (action) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(
                        Icons.check_circle_outline,
                        size: 18,
                        color: AppTheme.medicalBlue,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          action,
                          style: Theme.of(
                            context,
                          ).textTheme.bodyMedium?.copyWith(
                            color: AppTheme.textPrimary,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
            const SizedBox(height: 28),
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
