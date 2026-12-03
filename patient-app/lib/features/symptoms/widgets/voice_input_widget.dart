import 'package:flutter/material.dart';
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

  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      duration: const Duration(milliseconds: 800),
      vsync: this,
    );
    _pulseAnimation = Tween<double>(begin: 1.0, end: 1.3).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
    _initSpeech();
  }

  Future<void> _initSpeech() async {
    try {
      _speechAvailable = await _speech.initialize(
        onError: (error) {
          setState(() => _isListening = false);
          _pulseController.stop();
        },
        onStatus: (status) {
          if (status == 'done' || status == 'notListening') {
            setState(() => _isListening = false);
            _pulseController.stop();
          }
        },
      );
    } catch (_) {
      _speechAvailable = false;
    }
    setState(() => _initialized = true);

    if (!_speechAvailable && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Voice input unavailable. Please type your symptoms.',
          ),
        ),
      );
    }
  }

  Future<void> _toggleListening() async {
    if (!_speechAvailable) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Voice input unavailable. Please type your symptoms.',
          ),
        ),
      );
      return;
    }

    if (_isListening) {
      await _speech.stop();
      setState(() => _isListening = false);
      _pulseController.stop();
    } else {
      // Check if locale is available
      final locales = await _speech.locales();
      final localeIds = locales.map((l) => l.localeId).toList();
      final targetLocale = widget.selectedLocale;

      // Try exact match, then prefix match (e.g. en_IN → en)
      String? resolvedLocale;
      if (localeIds.contains(targetLocale)) {
        resolvedLocale = targetLocale;
      } else {
        final prefix = targetLocale.split('_').first;
        final match = localeIds
            .where((id) => id.startsWith(prefix))
            .toList();
        if (match.isNotEmpty) {
          resolvedLocale = match.first;
        }
      }

      if (resolvedLocale == null) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(
                'Voice input unavailable for ${widget.selectedLocale}. Please type your symptoms.',
              ),
            ),
          );
        }
        return;
      }

      setState(() {
        _isListening = true;
        _liveText = '';
      });
      _pulseController.repeat(reverse: true);

      await _speech.listen(
        localeId: resolvedLocale,
        onResult: (result) {
          setState(() => _liveText = result.recognizedWords);
          if (result.finalResult) {
            widget.onTranscription(result.recognizedWords);
            setState(() => _isListening = false);
            _pulseController.stop();
          }
        },
        listenFor: const Duration(seconds: 30),
        pauseFor: const Duration(seconds: 4),
      );
    }
  }

  @override
  void dispose() {
    _pulseController.dispose();
    _speech.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_initialized) {
      return const SizedBox(
        height: 48,
        child: Center(
          child: SizedBox(
            width: 20,
            height: 20,
            child: CircularProgressIndicator(strokeWidth: 2),
          ),
        ),
      );
    }

    return Column(
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              'Language: ',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: AppTheme.textSecondary,
              ),
            ),
            TextButton(
              onPressed: () => widget.onLanguageChanged('en_IN'),
              style: TextButton.styleFrom(
                foregroundColor:
                    widget.selectedLocale == 'en_IN'
                        ? AppTheme.medicalBlue
                        : AppTheme.textSecondary,
                padding: const EdgeInsets.symmetric(horizontal: 8),
              ),
              child: Text(
                'EN',
                style: TextStyle(
                  fontWeight:
                      widget.selectedLocale == 'en_IN'
                          ? FontWeight.bold
                          : FontWeight.normal,
                ),
              ),
            ),
            TextButton(
              onPressed: () => widget.onLanguageChanged('ta_IN'),
              style: TextButton.styleFrom(
                foregroundColor:
                    widget.selectedLocale == 'ta_IN'
                        ? AppTheme.medicalBlue
                        : AppTheme.textSecondary,
                padding: const EdgeInsets.symmetric(horizontal: 8),
              ),
              child: Text(
                'TA',
                style: TextStyle(
                  fontWeight:
                      widget.selectedLocale == 'ta_IN'
                          ? FontWeight.bold
                          : FontWeight.normal,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        if (_speechAvailable) ...[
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
                      color:
                          _isListening
                              ? AppTheme.medicalBlue
                              : AppTheme.medicalBlue.withOpacity(0.12),
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      _isListening ? Icons.mic : Icons.mic_none,
                      color:
                          _isListening ? Colors.white : AppTheme.medicalBlue,
                      size: 28,
                    ),
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _isListening ? 'Listening...' : 'Tap to speak',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: AppTheme.textSecondary,
            ),
          ),
          if (_liveText.isNotEmpty) ...[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: const Color(0xFFF1F5F9),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                _liveText,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.textPrimary,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ),
          ],
        ],
      ],
    );
  }
}
