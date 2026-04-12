import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../models/detection_result.dart';

/// Màn hình lịch sử nhận diện
class HistoryScreen extends StatefulWidget {
  final ApiClient apiClient;

  const HistoryScreen({super.key, required this.apiClient});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  List<DetectionResult> _history = [];
  bool _isLoading = false;
  String _filter = 'all'; // all, recyclable, organic, other

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  Future<void> _loadHistory() async {
    setState(() => _isLoading = true);
    final results = await widget.apiClient.getHistory(limit: 50);
    if (mounted) {
      setState(() {
        _history = results;
        _isLoading = false;
      });
    }
  }

  List<DetectionResult> get _filteredHistory {
    if (_filter == 'all') return _history;
    return _history.where((r) => r.label == _filter).toList();
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: _loadHistory,
      color: const Color(0xFF00C896),
      backgroundColor: const Color(0xFF1E1E2E),
      child: Column(
        children: [
          // Filter tabs
          _buildFilterRow(),
          // List
          Expanded(
            child: _isLoading
                ? const Center(
                    child: CircularProgressIndicator(
                      color: Color(0xFF00C896),
                    ),
                  )
                : _filteredHistory.isEmpty
                    ? _buildEmpty()
                    : ListView.builder(
                        padding: const EdgeInsets.all(16),
                        itemCount: _filteredHistory.length,
                        itemBuilder: (context, i) =>
                            _HistoryItem(result: _filteredHistory[i]),
                      ),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterRow() {
    final filters = [
      ('all', 'Tất cả', '📋'),
      ('recyclable', 'Tái chế', '♻️'),
      ('organic', 'Hữu cơ', '🌿'),
      ('other', 'Rác khác', '🗑️'),
    ];

    return Container(
      color: const Color(0xFF0D0D1A),
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(
          children: filters.map((f) {
            final (value, label, icon) = f;
            final isActive = _filter == value;
            return GestureDetector(
              onTap: () => setState(() => _filter = value),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                margin: const EdgeInsets.only(right: 8),
                padding:
                    const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                decoration: BoxDecoration(
                  color: isActive
                      ? const Color(0xFF00C896).withOpacity(0.15)
                      : Colors.transparent,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(
                    color: isActive
                        ? const Color(0xFF00C896)
                        : Colors.white.withOpacity(0.15),
                  ),
                ),
                child: Text(
                  '$icon $label',
                  style: TextStyle(
                    color: isActive ? const Color(0xFF00C896) : Colors.white54,
                    fontSize: 12,
                    fontWeight:
                        isActive ? FontWeight.bold : FontWeight.normal,
                  ),
                ),
              ),
            );
          }).toList(),
        ),
      ),
    );
  }

  Widget _buildEmpty() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Text('📭', style: TextStyle(fontSize: 48)),
          const SizedBox(height: 12),
          Text(
            'Chưa có lịch sử',
            style: TextStyle(color: Colors.white.withOpacity(0.4), fontSize: 16),
          ),
          const SizedBox(height: 8),
          const Text(
            'Kéo xuống để tải lại',
            style: TextStyle(color: Colors.white24, fontSize: 12),
          ),
        ],
      ),
    );
  }
}

class _HistoryItem extends StatelessWidget {
  final DetectionResult result;

  const _HistoryItem({required this.result});

  @override
  Widget build(BuildContext context) {
    final color = Color(result.color);
    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFF1E1E2E),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.2)),
      ),
      child: Row(
        children: [
          // Icon
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: color.withOpacity(0.12),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Center(
              child: Text(result.icon, style: const TextStyle(fontSize: 22)),
            ),
          ),
          const SizedBox(width: 12),
          // Label + time
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  result.labelDisplay,
                  style: TextStyle(
                    color: color,
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  '${result.timestamp.day}/${result.timestamp.month} '
                  '${result.timestamp.hour.toString().padLeft(2, '0')}:'
                  '${result.timestamp.minute.toString().padLeft(2, '0')}',
                  style:
                      const TextStyle(color: Colors.white38, fontSize: 11),
                ),
              ],
            ),
          ),
          // Confidence
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: color.withOpacity(0.12),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              result.confidencePercent,
              style: TextStyle(
                color: color,
                fontSize: 12,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
