import 'package:flutter/material.dart';
import '../models/detection_result.dart';

/// Hiển thị kết quả nhận diện mới nhất với animation pulse
class ResultCard extends StatefulWidget {
  final DetectionResult? result;
  final bool isLoading;
  final bool isKiosk;

  const ResultCard({
    super.key,
    required this.result,
    this.isLoading = false,
    this.isKiosk = false,
  });

  @override
  State<ResultCard> createState() => _ResultCardState();
}

class _ResultCardState extends State<ResultCard> {


  @override
  Widget build(BuildContext context) {
    final result = widget.result;
    final color = result != null
        ? Color(result.color)
        : const Color(0xFF3D3D5C);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            colors: [
              color.withOpacity(0.15),
              color.withOpacity(0.05),
            ],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: color.withOpacity(0.4), width: 1.5),
          boxShadow: [
            BoxShadow(
              color: color.withOpacity(0.2),
              blurRadius: 20,
              offset: const Offset(0, 4),
            ),
          ],
        ),
      child: result == null
          ? _buildWaiting()
          : _buildResult(result, color),
    );
  }

  Widget _buildWaiting() {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Text('⏳', style: TextStyle(fontSize: widget.isKiosk ? 80 : 48)),
        const SizedBox(height: 12),
        Text(
          'Đang chờ rác...',
          style: TextStyle(
            color: Colors.white.withOpacity(0.6),
            fontSize: widget.isKiosk ? 24 : 16,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          'Đưa rác trước camera',
          style: TextStyle(
            color: Colors.white.withOpacity(0.4),
            fontSize: 13,
          ),
        ),
      ],
    );
  }

  Widget _buildResult(DetectionResult result, Color color) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        // Icon + Label
        Text(result.icon, style: TextStyle(fontSize: widget.isKiosk ? 96 : 56)),
        const SizedBox(height: 12),
        Text(
          result.labelDisplay,
          style: TextStyle(
            color: color,
            fontSize: widget.isKiosk ? 48 : 28,
            fontWeight: FontWeight.bold,
            letterSpacing: 0.5,
          ),
        ),
        const SizedBox(height: 8),
        // Confidence bar
        _ConfidenceBar(confidence: result.confidence, color: color),
        const SizedBox(height: 8),
        Text(
          'Độ tin cậy: ${result.confidencePercent}',
          style: TextStyle(color: Colors.white.withOpacity(0.7), fontSize: widget.isKiosk ? 18 : 13),
        ),
        if (!widget.isKiosk) ...[
          const SizedBox(height: 16),
          // Models info
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              _ModelChip(label: result.detectModel, icon: Icons.document_scanner, color: color),
              const SizedBox(width: 8),
              _ModelChip(label: result.classifyModel, icon: Icons.category, color: color),
            ],
          ),
          const SizedBox(height: 16),
          // Probabilities
          _ProbabilitiesRow(probabilities: result.probabilities),
          const SizedBox(height: 12),
          Text(
            '${result.timestamp.hour.toString().padLeft(2, '0')}:'
            '${result.timestamp.minute.toString().padLeft(2, '0')}:'
            '${result.timestamp.second.toString().padLeft(2, '0')}',
            style: TextStyle(
              color: Colors.white.withOpacity(0.4),
              fontSize: 12,
            ),
          ),
        ] else ...[
          const SizedBox(height: 24),
          _ProbabilitiesRow(probabilities: result.probabilities, isKiosk: true),
        ]
      ],
    );
  }
}

class _ModelChip extends StatelessWidget {
  final String label;
  final IconData icon;
  final Color color;

  const _ModelChip({required this.label, required this.icon, required this.color});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 12, color: color),
          const SizedBox(width: 4),
          Text(label, style: TextStyle(color: color, fontSize: 10, fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}

class _ConfidenceBar extends StatelessWidget {
  final double confidence;
  final Color color;

  const _ConfidenceBar({required this.confidence, required this.color});

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(4),
      child: LinearProgressIndicator(
        value: confidence,
        backgroundColor: Colors.white.withOpacity(0.1),
        valueColor: AlwaysStoppedAnimation<Color>(color),
        minHeight: 6,
      ),
    );
  }
}

class _ProbabilitiesRow extends StatelessWidget {
  final Map<String, double> probabilities;
  final bool isKiosk;

  const _ProbabilitiesRow({required this.probabilities, this.isKiosk = false});

  @override
  Widget build(BuildContext context) {
    final items = [
      ('recyclable', '♻️', const Color(0xFF00C896)),
      ('organic', '🌿', const Color(0xFFFF9500)),
      ('other', '🗑️', const Color(0xFF8B8B9E)),
    ];

    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: items.map((item) {
        final (label, icon, color) = item;
        final prob = probabilities[label] ?? 0.0;
        return Column(
          children: [
            Text(icon, style: TextStyle(fontSize: isKiosk ? 24 : 16)),
            const SizedBox(height: 2),
            Text(
              '${(prob * 100).toStringAsFixed(0)}%',
              style: TextStyle(color: color, fontSize: isKiosk ? 18 : 12, fontWeight: FontWeight.bold),
            ),
          ],
        );
      }).toList(),
    );
  }
}
