import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import '../providers/prescription_provider.dart';
import '../../medications/providers/medication_provider.dart';
import '../../../core/api/dio_client.dart';
import '../../../app/theme.dart';
import '../../../shared/widgets/app_button.dart';

class _EditableMedicine {
  final TextEditingController name;
  final TextEditingController dosage;
  final TextEditingController frequency;
  final TextEditingController duration;
  final TextEditingController instructions;

  _EditableMedicine({
    String name = '',
    String dosage = '',
    String frequency = 'once daily',
    String duration = '5 days',
    String instructions = '',
  }) : name = TextEditingController(text: name),
       dosage = TextEditingController(text: dosage),
       frequency = TextEditingController(text: frequency),
       duration = TextEditingController(text: duration),
       instructions = TextEditingController(text: instructions);

  void dispose() {
    name.dispose();
    dosage.dispose();
    frequency.dispose();
    duration.dispose();
    instructions.dispose();
  }
}

class PrescriptionUploadScreen extends ConsumerStatefulWidget {
  const PrescriptionUploadScreen({super.key});

  @override
  ConsumerState<PrescriptionUploadScreen> createState() =>
      _PrescriptionUploadScreenState();
}

class _PrescriptionUploadScreenState
    extends ConsumerState<PrescriptionUploadScreen> {
  final _doctorCtrl = TextEditingController();
  final _diagnosisCtrl = TextEditingController();
  final _ocrTextCtrl = TextEditingController();
  final List<_EditableMedicine> _medicines = [];

  String? _filePath;
  String? _fileUrl;
  String? _fileName;
  double? _confidence;
  bool _extracting = false;
  bool _saving = false;
  String? _extractError;

  @override
  void dispose() {
    _doctorCtrl.dispose();
    _diagnosisCtrl.dispose();
    _ocrTextCtrl.dispose();
    for (final m in _medicines) {
      m.dispose();
    }
    super.dispose();
  }

  Future<void> _pickImage(ImageSource source) async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: source, imageQuality: 85);
    if (picked == null) return;
    await _uploadAndExtract(picked.path, picked.name);
  }

  Future<void> _pickPdf() async {
    final res = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'png', 'jpg', 'jpeg'],
    );
    if (res == null || res.files.single.path == null) return;
    await _uploadAndExtract(res.files.single.path!, res.files.single.name);
  }

  Future<void> _uploadAndExtract(String path, String name) async {
    setState(() {
      _extracting = true;
      _extractError = null;
    });
    try {
      final formData = FormData.fromMap({
        'file': await MultipartFile.fromFile(path, filename: name),
      });
      final resp = await DioClient.instance.postMultipart<Map<String, dynamic>>(
        '/api/prescriptions/upload-extract',
        formData: formData,
      );
      final data = resp.data ?? {};
      _filePath = data['file_path']?.toString();
      _fileUrl = data['file_url']?.toString();
      _fileName = data['file_name']?.toString() ?? name;
      _confidence = (data['confidence_score'] as num?)?.toDouble();
      _ocrTextCtrl.text = data['raw_ocr_text']?.toString() ?? '';
      if (data['doctor_name'] != null) {
        _doctorCtrl.text = data['doctor_name'].toString();
      }
      if (data['diagnosis'] != null) {
        _diagnosisCtrl.text = data['diagnosis'].toString();
      }

      for (final m in _medicines) {
        m.dispose();
      }
      _medicines.clear();
      final rawMeds = (data['medicines'] as List<dynamic>?) ?? [];
      for (final m in rawMeds) {
        final map = m as Map<String, dynamic>;
        _medicines.add(
          _EditableMedicine(
            name: map['medicine_name']?.toString() ?? '',
            dosage: map['dosage']?.toString() ?? '',
            frequency: map['frequency']?.toString() ?? 'once daily',
            duration: map['duration']?.toString() ?? '5 days',
            instructions: map['instructions']?.toString() ?? '',
          ),
        );
      }
      if (_medicines.isEmpty) {
        _medicines.add(_EditableMedicine());
      }
    } catch (e) {
      _extractError = e.toString();
      if (_medicines.isEmpty) {
        _medicines.add(_EditableMedicine());
      }
    } finally {
      if (mounted) setState(() => _extracting = false);
    }
  }

  Future<void> _savePrescription() async {
    final medsPayload = _medicines
        .where((m) => m.name.text.trim().isNotEmpty)
        .map(
          (m) => {
            'medicine_name': m.name.text.trim(),
            'dosage': m.dosage.text.trim(),
            'frequency': m.frequency.text.trim(),
            'duration': m.duration.text.trim(),
            'instructions': m.instructions.text.trim(),
          },
        )
        .toList();

    if (medsPayload.isEmpty && _ocrTextCtrl.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Upload a prescription or add at least one medicine.')),
      );
      return;
    }

    setState(() => _saving = true);
    try {
      await DioClient.instance.post<dynamic>(
        '/api/prescriptions',
        data: {
          'doctor_name': _doctorCtrl.text.trim().isEmpty ? null : _doctorCtrl.text.trim(),
          'diagnosis': _diagnosisCtrl.text.trim().isEmpty ? null : _diagnosisCtrl.text.trim(),
          'raw_ocr_text': _ocrTextCtrl.text.trim().isEmpty ? null : _ocrTextCtrl.text.trim(),
          'confidence_score': _confidence,
          'file_path': _filePath,
          'file_url': _fileUrl,
          'file_name': _fileName,
          'medicines': medsPayload,
          'auto_create_schedule': true,
        },
      );
      await ref.read(prescriptionProvider.notifier).fetchPrescriptions();
      await ref.read(medicationProvider.notifier).fetchSchedules();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Prescription saved and medication schedule created!'),
          backgroundColor: Color(0xFF0D9488),
        ),
      );
      context.pop();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.toString()), backgroundColor: const Color(0xFFDC2626)),
      );
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Upload Prescription')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Scan or Upload Prescription',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _extracting ? null : () => _pickImage(ImageSource.camera),
                    icon: const Icon(Icons.camera_alt_outlined, size: 18),
                    label: const Text('Camera'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _extracting ? null : () => _pickImage(ImageSource.gallery),
                    icon: const Icon(Icons.photo_library_outlined, size: 18),
                    label: const Text('Gallery'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _extracting ? null : _pickPdf,
                    icon: const Icon(Icons.picture_as_pdf_outlined, size: 18),
                    label: const Text('PDF'),
                  ),
                ),
              ],
            ),
            if (_extracting) ...[
              const SizedBox(height: 16),
              const LinearProgressIndicator(),
              const SizedBox(height: 6),
              const Text('Extracting medicines via OCR & AI…', style: TextStyle(fontSize: 12)),
            ],
            if (_extractError != null) ...[
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFFEF2F2),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  _extractError!,
                  style: const TextStyle(fontSize: 12, color: Color(0xFFB91C1C)),
                ),
              ),
            ],
            if (_fileName != null) ...[
              const SizedBox(height: 12),
              Chip(
                avatar: const Icon(Icons.check_circle, size: 16, color: AppTheme.medicalTeal),
                label: Text(
                  '$_fileName${_confidence != null ? ' (OCR ${_confidence!.round()}%)' : ''}',
                ),
              ),
            ],
            const SizedBox(height: 16),
            TextField(
              controller: _doctorCtrl,
              decoration: const InputDecoration(labelText: 'Prescribing Doctor (Optional)'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _diagnosisCtrl,
              decoration: const InputDecoration(labelText: 'Diagnosis / Notes (Optional)'),
            ),
            const SizedBox(height: 18),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Extracted Medicines (Review & Edit)',
                  style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                ),
                TextButton.icon(
                  onPressed: () => setState(() => _medicines.add(_EditableMedicine())),
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Add'),
                ),
              ],
            ),
            ...List.generate(_medicines.length, (i) {
              final m = _medicines[i];
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: m.name,
                              decoration: const InputDecoration(labelText: 'Medicine Name *'),
                            ),
                          ),
                          IconButton(
                            icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
                            onPressed: () => setState(() {
                              _medicines.removeAt(i).dispose();
                            }),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: m.dosage,
                              decoration: const InputDecoration(labelText: 'Dosage (e.g. 500mg)'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: TextField(
                              controller: m.frequency,
                              decoration: const InputDecoration(labelText: 'Frequency'),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: m.duration,
                              decoration: const InputDecoration(labelText: 'Duration'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: TextField(
                              controller: m.instructions,
                              decoration: const InputDecoration(labelText: 'Instructions'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              );
            }),
            const SizedBox(height: 20),
            AppButton(
              label: 'Save Prescription & Create Reminders',
              onPressed: _savePrescription,
              isLoading: _saving,
            ),
          ],
        ),
      ),
    );
  }
}
