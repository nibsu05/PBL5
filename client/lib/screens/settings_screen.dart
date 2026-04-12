import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../widgets/status_badge.dart';
import 'mode_selection_screen.dart';
import 'account_management_screen.dart';

class SettingsScreen extends StatefulWidget {
  final ApiClient apiClient;

  const SettingsScreen({
    super.key,
    required this.apiClient,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  Map<String, dynamic>? _healthData;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    setState(() => _isLoading = true);
    final health = await widget.apiClient.getHealthDetails();
    if (mounted) {
      setState(() {
        _healthData = health;
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D1A),
      appBar: AppBar(
        title: const Text('Cài đặt & Môi trường'),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _loadData,
          )
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: Color(0xFF00C896)))
          : SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildSectionTitle('Thông tin Trí tuệ Nhân tạo'),
                  _buildModelInfoCard(),
                  const SizedBox(height: 24),
                  _buildSectionTitle('Trạng thái Hệ thống'),
                  _buildSystemStatus(),
                  const SizedBox(height: 48),
                  SizedBox(
                    width: double.infinity,
                    height: 54,
                    child: ElevatedButton.icon(
                      onPressed: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(builder: (_) => AccountManagementScreen(apiClient: widget.apiClient)),
                        );
                      },
                      icon: const Icon(Icons.group),
                      label: const Text('Quản lý Tài khoản', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFFB48EFF).withOpacity(0.1),
                        foregroundColor: const Color(0xFFB48EFF),
                        elevation: 0,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(16),
                          side: BorderSide(color: const Color(0xFFB48EFF).withOpacity(0.5)),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  SizedBox(
                    width: double.infinity,
                    height: 54,
                    child: ElevatedButton.icon(
                      onPressed: () => _handleLogout(context),
                      icon: const Icon(Icons.logout),
                      label: const Text('Đăng Xuất', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.redAccent.withOpacity(0.1),
                        foregroundColor: Colors.redAccent,
                        elevation: 0,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(16),
                          side: BorderSide(color: Colors.redAccent.withOpacity(0.5)),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
    );
  }

  Widget _buildSectionTitle(String title) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12.0),
      child: Text(
        title,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 18,
          fontWeight: FontWeight.bold,
        ),
      ),
    );
  }

  void _handleLogout(BuildContext context) {
    widget.apiClient.setToken(''); // Xóa token
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(
        builder: (_) => ModeSelectionScreen(
          serverBaseUrl: widget.apiClient.baseUrl,
          serverWsUrl: widget.apiClient.baseUrl.replaceFirst('http', 'ws') + '/stream',
        ),
      ),
      (route) => false,
    );
  }

  Widget _buildModelInfoCard() {
    final detData = _healthData?['components']?['detection_model'] ?? {};
    final clsData = _healthData?['components']?['classification_model'] ?? {};

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1E1E2E),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white10),
      ),
      child: Column(
        children: [
          _buildInfoRow('Mô hình Nhận diện', detData['message'] == 'ready' ? 'YOLO11m' : 'Chưa tải', icon: Icons.document_scanner),
          const Divider(color: Colors.white10, height: 16),
          _buildInfoRow('Thiết bị (Nhận diện)', detData['device']?.toString().toUpperCase() ?? 'N/A', icon: Icons.memory),
          const Divider(color: Colors.white10, height: 16),
          _buildInfoRow('Mô hình Phân loại', clsData['message'] == 'ready' ? 'EfficientNet-B0' : 'Chưa tải', icon: Icons.category),
          const Divider(color: Colors.white10, height: 16),
          _buildInfoRow('Thiết bị (Phân loại)', clsData['device']?.toString().toUpperCase() ?? 'CPU', icon: Icons.memory),
        ],
      ),
    );
  }

  Widget _buildSystemStatus() {
    final camData = _healthData?['components']?['camera'] ?? {};
    final pipeData = _healthData?['components']?['pipeline'] ?? {};

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1E1E2E),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white10),
      ),
      child: Column(
        children: [
          _buildInfoRow('Dịch vụ Camera', camData['running'] == true ? 'Đang chạy' : 'Đã ngắt', icon: Icons.videocam),
          const Divider(color: Colors.white10, height: 16),
          _buildInfoRow('Tốc độ xử lý AI', '${pipeData['pipeline_fps'] ?? 0} FPS', icon: Icons.speed),
          const Divider(color: Colors.white10, height: 16),
          _buildInfoRow('Chuỗi mục tiêu (Streak)', '${pipeData['current_streak'] ?? 0} / ${pipeData['min_consecutive_frames'] ?? 3}', icon: Icons.track_changes),
          const Divider(color: Colors.white10, height: 16),
          _buildInfoRow('Tổng kết nối Client', '${_healthData?['connections']?['realtime_websocket_clients'] ?? 0}', icon: Icons.people),
        ],
      ),
    );
  }

  Widget _buildInfoRow(String label, String value, {required IconData icon}) {
    return Row(
      children: [
        Icon(icon, color: const Color(0xFFB48EFF), size: 20),
        const SizedBox(width: 12),
        Text(label, style: const TextStyle(color: Colors.white70, fontSize: 14)),
        const Spacer(),
        Text(
          value,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 14,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }
}
