import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../services/api_client.dart';
import 'kiosk_screen.dart';
import 'login_screen.dart';

class ModeSelectionScreen extends StatelessWidget {
  final String serverBaseUrl;
  final String serverWsUrl;

  const ModeSelectionScreen({
    super.key,
    required this.serverBaseUrl,
    required this.serverWsUrl,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D1A),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                'SmartBin 🗑️',
                style: GoogleFonts.outfit(
                  color: Colors.white,
                  fontSize: 42,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 12),
              const Text(
                'Vui lòng chọn chế độ hoạt động',
                style: TextStyle(color: Colors.white60, fontSize: 16),
              ),
              const SizedBox(height: 64),
              _ModeCard(
                title: 'Màn hình Khu vực (Kiosk)',
                subtitle: 'Dành cho Học sinh tại thùng rác',
                icon: Icons.monitor_rounded,
                color: const Color(0xFF00C896),
                onTap: () {
                  Navigator.of(context).pushReplacement(
                    MaterialPageRoute(
                      builder: (_) => KioskScreen(
                        serverBaseUrl: serverBaseUrl,
                        serverWsUrl: serverWsUrl,
                      ),
                    ),
                  );
                },
              ),
              const SizedBox(height: 24),
              _ModeCard(
                title: 'Bảng Điều Khiển',
                subtitle: 'Dành cho Giáo viên giám sát',
                icon: Icons.admin_panel_settings_rounded,
                color: const Color(0xFFB48EFF),
                onTap: () {
                  final apiClient = ApiClient(baseUrl: serverBaseUrl);
                  Navigator.of(context).pushReplacement(
                    MaterialPageRoute(
                      builder: (_) => LoginScreen(
                        apiClient: apiClient,
                        serverWsUrl: serverWsUrl,
                      ),
                    ),
                  );
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ModeCard extends StatelessWidget {
  final String title;
  final String subtitle;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;

  const _ModeCard({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(20),
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          color: color.withOpacity(0.1),
          border: Border.all(color: color.withOpacity(0.3), width: 1.5),
          borderRadius: BorderRadius.circular(20),
        ),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: color.withOpacity(0.2),
                shape: BoxShape.circle,
              ),
              child: Icon(icon, size: 36, color: color),
            ),
            const SizedBox(width: 24),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      color: color,
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: TextStyle(
                      color: Colors.white.withOpacity(0.6),
                      fontSize: 14,
                    ),
                  ),
                ],
              ),
            ),
            Icon(Icons.chevron_right, color: Colors.white.withOpacity(0.3)),
          ],
        ),
      ),
    );
  }
}
