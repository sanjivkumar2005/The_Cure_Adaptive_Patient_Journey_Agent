import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;
import '../../../app/theme.dart';

class VoiceInputWidget extends StatefulWidget {
  final void Function(String text) onTranscription;
  final void Function(String localeId) onLanguageChanged;
  final String selectedLocale;

  const VoiceInputWidget({
    super.key,
    required this.onTranscription,
    required this.onLanguageChanged,
    this.selectedLocale = 'en_IN',
  });

  @override
  State<VoiceInputWidget> createState() => _VoiceInputWidgetState();
}

class _VoiceInputWidgetState extends State<VoiceInputWidget>
    with SingleTickerProviderStateMixin {
  final stt.SpeechToText _speech = stt.SpeechToText();
  bool _isListening = false;
  bool _speechAvailable = false;
  bool _initialized = false;
  String _liveText = '';
  String? _statusMessage;

  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      duration: const Duration(milliseconds: 800),
      vsync: this,
    );
    _pulseAnimation = Tween<double>(begin: 1.0, end: 1.25).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
    _initSpeech();
  }

  Future<void> _initSpeech() async {
    try {
      final micStatus = await Permission.microphone.request();
      if (!micStatus.isGranted) {
        if (mounted) {
          setState(() {
            _speechAvailable = false;
            _initialized = true;
            _statusMessage = 'Microphone permission denied. Please type your symptoms below.';
          });
        }
        return;
      }

      _speechAvailable = await _speech.initialize(
        onError: (error) {
          if (!mounted) return;
          setState(() {
            _isListening = false;
            _statusMessage = 'Voice recognition error (${error.errorMsg}). You can type below.';
          });
          _pulseController.stop();
        },
        onStatus: (status) {
          if (!mounted) return;
          if (status == 'done' || status == 'notListening') {
            setState(() => _isListening = false);
            _pulseController.stop();
          }
        },
      );
    } catch (_) {
      _speechAvailable = false;
    }
    if (mounted) {
      setState(() {
        _initialized = true;
        if (!_speechAvailable) {
          _statusMessage = 'Speech service unavailable on this device. Manual text entry is ready.';
        }
      });
    }
  }

  Future<String?> _resolveLocale(String target) async {
    final locales = await _speech.locales();
    if (locales.isEmpty) {
      // Some Android speech engines accept standard BCP-47 tags even when locales() is empty
      return target.replaceAll('_', '-');
    }
    final normalizedTarget = target.replaceAll('_', '-').toLowerCase();
    final langPrefix = normalizedTarget.split('-').first;

    for (final l in locales) {
      if (l.localeId.replaceAll('_', '-').toLowerCase() == normalizedTarget) {
        return l.localeId;
      }
    }
    for (final l in locales) {
      if (l.localeId.replaceAll('_', '-').toLowerCase().startsWith(langPrefix)) {
        return l.localeId;
      }
    }
    return null;
  }

  Future<void> _toggleListening() async {
    if (!_speechAvailable) {
      await _initSpeech();
      if (!_speechAvailable) return;
    }

    if (_isListening) {
      await _speech.stop();
      if (_liveText.trim().isNotEmpty) {
        widget.onTranscription(_liveText.trim());
      }
      setState(() => _isListening = false);
      _pulseController.stop();
      return;
    }

    final resolvedLocale = await _resolveLocale(widget.selectedLocale);
    if (resolvedLocale == null) {
      if (mounted) {
        final isTamil = widget.selectedLocale.startsWith('ta');
        setState(() {
          _statusMessage = isTamil
              ? 'Tamil voice pack (ta-IN) not installed on device. Please type in Tamil or English below.'
              : 'Selected voice language unavailable. Please type your symptoms below.';
        });
      }
      return;
    }

    setState(() {
      _isListening = true;
      _liveText = '';
      _statusMessage = null;
    });
    _pulseController.repeat(reverse: true);

    await _speech.listen(
      localeId: resolvedLocale,
      listenMode: stt.ListenMode.dictation,
      onResult: (result) {
        if (!mounted) return;
        setState(() => _liveText = result.recognizedWords);
        if (result.finalResult && result.recognizedWords.trim().isNotEmpty) {
          widget.onTranscription(result.recognizedWords.trim());
          setState(() => _isListening = false);
          _pulseController.stop();
        }
      },
      listenFor: const Duration(seconds: 30),
      pauseFor: const Duration(seconds: 4),
    );
  }

  @override
  void dispose() {
    _pulseController.dispose();
    _speech.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isTamil = widget.selectedLocale.startsWith('ta');

    if (!_initialized) {
      return const SizedBox(
        height: 48,
        child: Center(child: CircularProgressIndicator(strokeWidth: 2)),
      );
    }

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppTheme.border),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                'Voice & Input Language:',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(width: 8),
              ChoiceChip(
                label: const Text('English'),
                selected: !isTamil,
                onSelected: (_) => widget.onLanguageChanged('en_IN'),
              ),
              const SizedBox(width: 8),
              ChoiceChip(
                label: const Text('தமிழ் (Tamil)'),
                selected: isTamil,
                onSelected: (_) => widget.onLanguageChanged('ta_IN'),
              ),
            ],
          ),
          const SizedBox(height: 12),
          GestureDetector(
            onTap: _toggleListening,
            child: AnimatedBuilder(
              animation: _pulseAnimation,
              builder: (context, child) {
                return Transform.scale(
                  scale: _isListening ? _pulseAnimation.value : 1.0,
                  child: Container(
                    width: 64,
                    height: 64,
                    decoration: BoxDecoration(
                      color: _isListening
                          ? AppTheme.medicalTeal
                          : AppTheme.medicalBlue.withOpacity(0.12),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      _isListening ? Icons.stop_rounded : Icons.mic_rounded,
                      color: _isListening ? Colors.white : AppTheme.medicalBlue,
                      size: 30,
                    ),
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _isListening
                ? (isTamil ? 'கேட்கிறது... பேசவும்' : 'Listening... Speak now')
                : (isTamil ? 'தமிழில் பேச தட்டவும்' : 'Tap mic to speak symptoms'),
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: _isListening ? AppTheme.medicalTeal : AppTheme.textSecondary,
              fontWeight: FontWeight.w600,
            ),
          ),
          if (_liveText.isNotEmpty) ...[
            const SizedBox(height: 8),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: const Color(0xFFF1F5F9),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Text(
                _liveText,
                style: const TextStyle(fontStyle: FontStyle.italic),
              ),
            ),
          ],
          if (_statusMessage != null) ...[
            const SizedBox(height: 8),
            Text(
              _statusMessage!,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 12, color: Color(0xFFB45309)),
            ),
          ],
        ],
      ),
    );
  }
}
