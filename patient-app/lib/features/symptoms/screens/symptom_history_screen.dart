import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../providers/symptom_provider.dart';
import '../../../shared/widgets/empty_state_view.dart';
import '../../../shared/widgets/error_view.dart';
import '../../../shared/widgets/status_badge.dart';
import '../../../app/theme.dart';

class SymptomHistoryScreen extends ConsumerStatefulWidget {
  const SymptomHistoryScreen({super.key});

  @override
  ConsumerState<SymptomHistoryScreen> createState() =>
      _SymptomHistoryScreenState();
}

class _SymptomHistoryScreenState extends ConsumerState<SymptomHistoryScreen> {
  int? _expandedIndex;

  @override
  void initState() {
    super.initState();
    ref.read(symptomProvider.notifier).getHistory();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(symptomProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Symptom History')),
      body: state.isLoading
          ? const Center(child: CircularProgressIndicator())
          : state.error != null
          ? ErrorView(
            message: state.error!,
            onRetry: () => ref.read(symptomProvider.notifier).getHistory(),
          )
          : state.history.isEmpty
          ? const EmptyStateView(
            message: 'No symptoms reported yet.',
            icon: Icons.healing_outlined,
          )
          : ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: state.history.length + 1,
            itemBuilder: (context, index) {
              if (index == state.history.length) {
                return Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: TextButton(
                    onPressed: () =>
                        ref.read(symptomProvider.notifier).getHistory(),
                    child: const Text('Load More'),
                  ),
                );
              }

              final entry = state.history[index];
              final isExpanded = _expandedIndex == index;

              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: InkWell(
                  borderRadius: BorderRadius.circular(12),
                  onTap: () {
                    setState(
                      () =>
                          _expandedIndex =
                              isExpanded ? null : index,
                    );
                  },
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment:
                              MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              DateFormat('dd MMM yyyy, hh:mm a').format(
                                entry.reportedAt,
                              ),
                              style: Theme.of(
                                context,
                              ).textTheme.bodySmall?.copyWith(
                                color: AppTheme.textSecondary,
                              ),
                            ),
                            if (entry.analysis != null)
                              StatusBadge(
                                status: entry.analysis!.urgencyLevel,
                              ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          entry.description,
                          maxLines: isExpanded ? null : 2,
                          overflow: isExpanded
                              ? TextOverflow.visible
                              : TextOverflow.ellipsis,
                          style: Theme.of(
                            context,
                          ).textTheme.bodyMedium?.copyWith(
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        if (isExpanded && entry.analysis != null) ...[
                          const Divider(height: 16),
                          Text(
                            'Assessment',
                            style: Theme.of(
                              context,
                            ).textTheme.labelMedium?.copyWith(
                              fontWeight: FontWeight.w600,
                              color: AppTheme.textSecondary,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            entry.analysis!.assessmentText,
                            style: Theme.of(
                              context,
                            ).textTheme.bodySmall?.copyWith(
                              color: AppTheme.textPrimary,
                            ),
                          ),
                        ],
                        const SizedBox(height: 4),
                        Align(
                          alignment: Alignment.centerRight,
                          child: Icon(
                            isExpanded
                                ? Icons.expand_less
                                : Icons.expand_more,
                            color: AppTheme.textSecondary,
                            size: 18,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
    );
  }
}
