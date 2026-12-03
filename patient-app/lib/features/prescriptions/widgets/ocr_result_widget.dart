import 'package:flutter/material.dart';
import '../../../app/theme.dart';

class OcrResultWidget extends StatelessWidget {
  final String rawText;
  final double confidence;

  const OcrResultWidget({
    super.key,
    required this.rawText,
    required this.confidence,
  });

  @override
  Widget build(BuildContext context) {
    final confidencePct = (confidence * 100).round();
    final isLowConfidence = confidence < 0.6;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'OCR Confidence',
              style: Theme.of(context).textTheme.labelMedium?.copyWith(
                fontWeight: FontWeight.w600,
                color: AppTheme.textSecondary,
              ),
            ),
            Text(
              '$confidencePct%',
              style: TextStyle(
                fontWeight: FontWeight.bold,
                color: isLowConfidence
                    ? const Color(0xFFF59E0B)
                    : const Color(0xFF10B981),
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        ClipRRect(
          borderRadius: BorderRadius.circular(4),
          child: LinearProgressIndicator(
            value: confidence,
            backgroundColor: const Color(0xFFE2E8F0),
            valueColor: AlwaysStoppedAnimation<Color>(
              isLowConfidence
                  ? const Color(0xFFF59E0B)
                  : AppTheme.medicalBlue,
            ),
            minHeight: 8,
          ),
        ),
        if (isLowConfidence) ...[
          const SizedBox(height: 6),
          Row(
            children: [
              Icon(Icons.warning_amber, size: 14, color: const Color(0xFFF59E0B)),
              const SizedBox(width: 4),
              Text(
                'Low confidence — please review carefully',
                style: TextStyle(
                  fontSize: 12,
                  color: const Color(0xFFF59E0B),
                ),
              ),
            ],
          ),
        ],
        const SizedBox(height: 14),
        Text(
          'Raw OCR Text',
          style: Theme.of(context).textTheme.labelMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: AppTheme.textSecondary,
          ),
        ),
        const SizedBox(height: 6),
        Container(
          width: double.infinity,
          constraints: const BoxConstraints(maxHeight: 200),
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: const Color(0xFFF8FAFC),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: const Color(0xFFE2E8F0)),
          ),
          child: SingleChildScrollView(
            child: Text(
              rawText.isNotEmpty ? rawText : '(No OCR text available)',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                fontFamily: 'monospace',
                color: AppTheme.textPrimary,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
