import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/websocket_service.dart';
import '../services/api_client.dart';
import '../widgets/camera_card.dart';
import '../widgets/status_badge.dart';

/// Màn hình xem live feed (snapshot mới nhất + WebSocket status)
class LiveViewScreen extends StatefulWidget {
  final ApiClient apiClient;
  final String serverBaseUrl;

  const LiveViewScreen({
    super.key,
    required this.apiClient,
    required this.serverBaseUrl,
  });

  @override
  State<LiveViewScreen> createState() => _LiveViewScreenState();
}

class _LiveViewScreenState extends State<LiveViewScreen> {
  Map<String, dynamic>? _healthData;

  @override
  void initState() {
    super.initState();
    _loadHealth();
  }

  Future<void> _loadHealth() async {
    final h = await widget.apiClient.getHealthDetails();
    if (mounted) setState(() => _healthData = h);
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<WebSocketService>(
      builder: (context, ws, _) {
        final result = ws.latestResult;
        final cameraActive =
            _healthData?['components']?['camera']?['running'] == true;

        return RefreshIndicator(
          onRefresh: _loadHealth,
          color: const Color(0xFF00C896),
          backgroundColor: const Color(0xFF1E1E2E),
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Connection
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Live View',
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    StatusBadge(status: ws.status),
                  ],
                ),
                const SizedBox(height: 16),
                // Large camera view
                SizedBox(
                  height: 280,
                  child: CameraCard(
                    cameraActive: cameraActive,
                    snapshotUrl: result?.snapshotUrl,
                    serverBaseUrl: widget.serverBaseUrl,
                  ),
                ),
                const SizedBox(height: 20),
                // System Info
                _buildInfoSection(),
                const SizedBox(height: 20),
                // Component status
                const Text(
                  'Trạng thái hệ thống',
                  style: TextStyle(
                    color: Colors.white70,
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 8),
                ComponentStatusRow(healthData: _healthData),
                const SizedBox(height: 20),
                // Actions
                _buildActions(ws),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildInfoSection() {
    final pipeline = _healthData?['components']?['pipeline'];
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1E1E2E),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.white.withOpacity(0.06)),
      ),
      child: Column(
        children: [
          _InfoRow('Tổng frame', '${pipeline?["frame_count"] ?? 0}'),
          _InfoRow('Detections', '${pipeline?["total_detections"] ?? 0}'),
          _InfoRow('Classifications', '${pipeline?["total_classifications"] ?? 0}'),
          _InfoRow('Nhãn cuối', pipeline?["last_confirmed_label"] ?? 'Chưa có'),
        ],
      ),
    );
  }

  Widget _buildActions(WebSocketService ws) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Điều khiển',
          style: TextStyle(color: Colors.white70, fontSize: 14, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            Expanded(
              child: ElevatedButton.icon(
                onPressed: () {
                  ws.requestReset();
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text('Đã reset kết quả — sẵn sàng nhận diện mới'),
                      backgroundColor: Color(0xFF1E1E2E),
                    ),
                  );
                },
                icon: const Icon(Icons.refresh, size: 18),
                label: const Text('Reset pipeline'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF7B5EA7).withOpacity(0.3),
                  foregroundColor: const Color(0xFFB48EFF),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10),
                    side: const BorderSide(color: Color(0xFF7B5EA7), width: 0.5),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: ElevatedButton.icon(
                onPressed: _loadHealth,
                icon: const Icon(Icons.sync, size: 18),
                label: const Text('Làm mới status'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF00C896).withOpacity(0.15),
                  foregroundColor: const Color(0xFF00C896),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10),
                    side: const BorderSide(
                        color: Color(0xFF00C896), width: 0.5),
                  ),
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _InfoRow extends StatelessWidget {
  final String label;
  final String value;

  const _InfoRow(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(color: Colors.white38, fontSize: 13)),
          Text(value, style: const TextStyle(color: Colors.white70, fontSize: 13, fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}
