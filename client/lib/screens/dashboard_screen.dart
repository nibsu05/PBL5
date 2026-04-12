import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';

import '../services/api_client.dart';
import '../services/websocket_service.dart';
import '../models/detection_result.dart';
import '../widgets/result_card.dart';
import '../widgets/camera_card.dart';
import '../widgets/stats_panel.dart';

class DashboardScreen extends StatefulWidget {
  final ApiClient apiClient;
  final String serverBaseUrl;

  const DashboardScreen({
    super.key,
    required this.apiClient,
    required this.serverBaseUrl,
  });

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  DetectionStats _stats = DetectionStats.empty();
  bool _isLoading = true;
  Timer? _refreshTimer;

  @override
  void initState() {
    super.initState();
    _loadInitialData();
    _refreshTimer = Timer.periodic(
      const Duration(seconds: 30),
      (_) => _refreshStats(),
    );
  }

  Future<void> _loadInitialData() async {
    setState(() => _isLoading = true);
    await _refreshStats();
    setState(() => _isLoading = false);
  }

  Future<void> _refreshStats() async {
    final stats = await widget.apiClient.getStats();
    if (mounted) setState(() => _stats = stats);
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<WebSocketService>(
      builder: (context, ws, _) {
        final result = ws.latestResult;

        return RefreshIndicator(
          onRefresh: _loadInitialData,
          color: const Color(0xFF00C896),
          backgroundColor: const Color(0xFF1E1E2E),
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildHeader(ws),
                const SizedBox(height: 24),
                
                // Dashboard Action Row
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    _sectionLabel('📷 Camera Live'),
                    ElevatedButton.icon(
                      onPressed: ws.isRecognizing ? null : () => ws.requestReset(),
                      icon: ws.isRecognizing
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Color(0xFFB48EFF)))
                          : const Icon(Icons.restart_alt_rounded),
                      label: Text(ws.isRecognizing ? 'Đang...' : 'Nhận diện lại'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFFB48EFF).withOpacity(0.2),
                        disabledBackgroundColor: const Color(0xFFB48EFF).withOpacity(0.05),
                        foregroundColor: const Color(0xFFB48EFF),
                        disabledForegroundColor: const Color(0xFFB48EFF).withOpacity(0.5),
                        elevation: 0,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                          side: BorderSide(color: const Color(0xFFB48EFF).withOpacity(0.5)),
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                
                Container(
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(20),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withOpacity(0.3),
                        blurRadius: 15,
                        offset: const Offset(0, 5),
                      )
                    ],
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(20),
                    child: CameraCard(
                      cameraActive: true,
                      snapshotUrl: result?.snapshotUrl,
                      serverBaseUrl: widget.serverBaseUrl,
                    ),
                  ),
                ),
                
                const SizedBox(height: 24),
                _sectionLabel('🎯 Kết quả mới nhất'),
                const SizedBox(height: 12),
                ResultCard(result: result, isLoading: _isLoading),
                
                const SizedBox(height: 32),
                _sectionLabel('📊 Thống kê Phân loại'),
                const SizedBox(height: 12),
                StatsPanel(stats: _stats),
                
                const SizedBox(height: 80),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildHeader(WebSocketService ws) {
    final statusColor = ws.isConnected ? const Color(0xFF00C896) : Colors.redAccent;
    final statusText = ws.isConnected ? "Đã kết nối" : "Mất kết nối";

    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Dashboard Giáo viên',
              style: GoogleFonts.outfit(
                color: Colors.white,
                fontSize: 26,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 4),
            Row(
              children: [
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(color: statusColor, shape: BoxShape.circle),
                ),
                const SizedBox(width: 6),
                Text(
                  statusText,
                  style: TextStyle(color: statusColor, fontSize: 13, fontWeight: FontWeight.w500),
                ),
              ],
            ),
          ],
        ),
        Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: Colors.white.withOpacity(0.05),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.white10),
          ),
          child: const Icon(Icons.admin_panel_settings, color: Color(0xFFB48EFF)),
        ),
      ],
    );
  }

  Widget _sectionLabel(String text) {
    return Text(
      text,
      style: GoogleFonts.outfit(
        color: Colors.white,
        fontSize: 18,
        fontWeight: FontWeight.w600,
        letterSpacing: 0.3,
      ),
    );
  }
}
