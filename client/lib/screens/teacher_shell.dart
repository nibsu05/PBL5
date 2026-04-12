import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';

import '../services/api_client.dart';
import '../services/websocket_service.dart';
import '../services/video_stream_service.dart';
import 'dashboard_screen.dart';
import 'history_screen.dart';
import 'live_view_screen.dart';
import 'settings_screen.dart';
import 'mode_selection_screen.dart';

class TeacherShell extends StatefulWidget {
  final ApiClient apiClient;
  final String serverWsUrl;

  const TeacherShell({
    super.key,
    required this.apiClient,
    required this.serverWsUrl,
  });

  @override
  State<TeacherShell> createState() => _TeacherShellState();
}

class _TeacherShellState extends State<TeacherShell> {
  int _currentIndex = 0;
  late final List<Widget> _screens;

  @override
  void initState() {
    super.initState();
    _screens = [
      DashboardScreen(
        apiClient: widget.apiClient,
        serverBaseUrl: widget.apiClient.baseUrl,
      ),
      LiveViewScreen(
        apiClient: widget.apiClient,
        serverBaseUrl: widget.apiClient.baseUrl,
      ),
      HistoryScreen(apiClient: widget.apiClient),
      SettingsScreen(apiClient: widget.apiClient),
    ];
  }

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) {
            final ws = WebSocketService(
              wsUrl: widget.serverWsUrl,
              onServerLost: () {
                if (mounted) {
                  Navigator.of(context).pushAndRemoveUntil(
                    MaterialPageRoute(
                      builder: (_) => ModeSelectionScreen(
                        serverBaseUrl: widget.apiClient.baseUrl,
                        serverWsUrl: widget.serverWsUrl,
                      ),
                    ),
                    (route) => false,
                  );
                }
              },
            );
            ws.connect();
            return ws;
          },
        ),
        ChangeNotifierProvider(
          create: (_) {
            final videoWsUrl =
                widget.serverWsUrl.replaceFirst('/stream', '/video_stream');
            final videoWs = VideoStreamService(wsUrl: videoWsUrl);
            videoWs.connect();
            return videoWs;
          },
        ),
      ],
      child: Scaffold(
        backgroundColor: const Color(0xFF0D0D1A),
        body: SafeArea(child: _screens[_currentIndex]),
        bottomNavigationBar: _buildNavBar(),
      ),
    );
  }

  Widget _buildNavBar() {
    return Container(
      decoration: BoxDecoration(
        color: const Color(0xFF12121F),
        border: Border(
          top: BorderSide(color: Colors.white.withOpacity(0.06)),
        ),
      ),
      child: BottomNavigationBar(
        currentIndex: _currentIndex,
        onTap: (i) => setState(() => _currentIndex = i),
        backgroundColor: Colors.transparent,
        selectedItemColor: const Color(0xFF00C896),
        unselectedItemColor: Colors.white24,
        type: BottomNavigationBarType.fixed,
        selectedLabelStyle: GoogleFonts.inter(
          fontSize: 11,
          fontWeight: FontWeight.w600,
        ),
        unselectedLabelStyle: GoogleFonts.inter(fontSize: 11),
        elevation: 0,
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.dashboard_rounded),
            label: 'Dashboard',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.videocam_rounded),
            label: 'Live',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history_rounded),
            label: 'Lịch sử',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.settings_rounded),
            label: 'Cài đặt',
          ),
        ],
      ),
    );
  }
}
