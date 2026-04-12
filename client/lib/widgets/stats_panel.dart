import 'package:flutter/material.dart';
import '../models/detection_result.dart';

/// Panel thống kê nhanh: tổng số rác, tỉ lệ theo lớp
class StatsPanel extends StatelessWidget {
  final DetectionStats stats;

  const StatsPanel({super.key, required this.stats});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFF1E1E2E),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.08)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Thống kê hôm nay',
                style: TextStyle(
                  color: Colors.white.withOpacity(0.8),
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: const Color(0xFF7B5EA7).withOpacity(0.2),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Text(
                  'Tổng: ${stats.total}',
                  style: const TextStyle(
                    color: Color(0xFFB48EFF),
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _StatRow(
            label: 'Tái chế ♻️',
            count: stats.counts['recyclable'] ?? 0,
            percentage: stats.percentages['recyclable'] ?? 0.0,
            color: const Color(0xFF00C896),
          ),
          const SizedBox(height: 10),
          _StatRow(
            label: 'Hữu cơ 🌿',
            count: stats.counts['organic'] ?? 0,
            percentage: stats.percentages['organic'] ?? 0.0,
            color: const Color(0xFFFF9500),
          ),
          const SizedBox(height: 10),
          _StatRow(
            label: 'Rác khác 🗑️',
            count: stats.counts['other'] ?? 0,
            percentage: stats.percentages['other'] ?? 0.0,
            color: const Color(0xFF8B8B9E),
          ),
        ],
      ),
    );
  }
}

class _StatRow extends StatelessWidget {
  final String label;
  final int count;
  final double percentage;
  final Color color;

  const _StatRow({
    required this.label,
    required this.count,
    required this.percentage,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(
          width: 110,
          child: Text(
            label,
            style: const TextStyle(color: Colors.white70, fontSize: 13),
          ),
        ),
        Expanded(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: percentage / 100,
              backgroundColor: Colors.white.withOpacity(0.08),
              valueColor: AlwaysStoppedAnimation<Color>(color),
              minHeight: 8,
            ),
          ),
        ),
        const SizedBox(width: 10),
        SizedBox(
          width: 55,
          child: Text(
            '$count (${percentage.toStringAsFixed(0)}%)',
            style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.w600),
            textAlign: TextAlign.right,
          ),
        ),
      ],
    );
  }
}
