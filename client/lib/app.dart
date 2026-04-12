import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';

import 'screens/dashboard_screen.dart';
import 'screens/history_screen.dart';
import 'screens/live_view_screen.dart';
import 'screens/mode_selection_screen.dart';
import 'screens/settings_screen.dart';
import 'services/api_client.dart';
import 'services/server_discovery.dart';
import 'services/video_stream_service.dart';
import 'services/websocket_service.dart';

class PBL5App extends StatelessWidget {
  const PBL5App({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'PBL5 Smart Trash Bin',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0D0D1A),
        textTheme: GoogleFonts.interTextTheme(ThemeData.dark().textTheme),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF00C896),
          secondary: Color(0xFFB48EFF),
          surface: Color(0xFF1E1E2E),
        ),
        useMaterial3: true,
      ),
      home: const _DiscoveryScreen(),
    );
  }
}

class _DiscoveryScreen extends StatefulWidget {
  const _DiscoveryScreen();

  @override
  State<_DiscoveryScreen> createState() => _DiscoveryScreenState();
}

class _DiscoveryScreenState extends State<_DiscoveryScreen> {
  String _statusMessage = 'Searching for a reachable server on LAN...';
  bool _isError = false;

  @override
  void initState() {
    super.initState();
    _startDiscovery();
  }

  Future<void> _startDiscovery() async {
    setState(() {
      _statusMessage = 'Searching for a reachable server on LAN...';
      _isError = false;
    });

    String? finalIp;
    Map<String, dynamic>? lastSeenHealth;

    Future<bool> probeIp(String ip) async {
      final client = ApiClient(baseUrl: 'http://$ip:8000');
      final health = await client.getHealthDetails();
      if (health == null) {
        return false;
      }
      final hasExpectedShape = health['components'] is Map<String, dynamic> ||
          health.containsKey('ready_for_inference');
      if (!hasExpectedShape) {
        return false;
      }

      lastSeenHealth = health;
      finalIp = ip;
      return true;
    }

    final discoveredIp = await ServerDiscovery.discover();
    if (discoveredIp != null) {
      await probeIp(discoveredIp);
    }

    if (finalIp == null) {
      for (final ip in _buildFallbackIps()) {
        if (await probeIp(ip)) {
          break;
        }
      }
    }

    if (finalIp != null) {
      final baseUrl = 'http://$finalIp:8000';
      final wsUrl = 'ws://$finalIp:8000/stream';

      if (mounted) {
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(
            builder: (_) => ModeSelectionScreen(
              serverBaseUrl: baseUrl,
              serverWsUrl: wsUrl,
            ),
          ),
        );
      }
      return;
    }

    if (mounted) {
      setState(() {
        _statusMessage = _buildDiscoveryError(lastSeenHealth);
        _isError = true;
      });
    }
  }

  List<String> _buildFallbackIps() {
    final candidates = <String>[];
    final host = Uri.base.host;

    if (host.isNotEmpty) {
      candidates.add(host);
    }

    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      candidates.addAll(const ['10.0.2.2', '10.0.3.2']);
    }

    candidates.addAll(const ['127.0.0.1', 'localhost']);

    final seen = <String>{};
    return candidates.where((ip) => seen.add(ip)).toList();
  }

  String _buildDiscoveryError(Map<String, dynamic>? health) {
    if (health == null) {
      final androidHint = !kIsWeb &&
              defaultTargetPlatform == TargetPlatform.android
          ? '\nAndroid emulator: try 10.0.2.2 and make sure LAN HTTP is allowed.'
          : '';
      return 'No server responded on port 8000.\nCheck network, firewall, and server host/port.$androidHint';
    }

    final issues = (health['issues'] as List<dynamic>? ?? const [])
        .map((e) => e.toString())
        .where((e) => e.isNotEmpty)
        .toList();

    if (issues.isEmpty) {
      return 'A server responded, but its health payload is incomplete.';
    }

    return 'Server responded but is not ready for inference yet:\n${issues.join(', ')}';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (!_isError)
              const CircularProgressIndicator(color: Color(0xFF00C896)),
            if (_isError)
              const Icon(Icons.error_outline,
                  color: Colors.redAccent, size: 48),
            const SizedBox(height: 24),
            Text(
              _statusMessage,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 16, color: Colors.white70),
            ),
            if (_isError) ...[
              const SizedBox(height: 24),
              ElevatedButton.icon(
                onPressed: _startDiscovery,
                icon: const Icon(Icons.refresh),
                label: const Text('Retry'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF00C896),
                  foregroundColor: Colors.white,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _MainShell extends StatefulWidget {
  final String serverBaseUrl;
  final String serverWsUrl;

  const _MainShell({
    required this.serverBaseUrl,
    required this.serverWsUrl,
  });

  @override
  State<_MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<_MainShell> {
  int _currentIndex = 0;
  late final ApiClient _apiClient;
  late final List<Widget> _screens;

  @override
  void initState() {
    super.initState();
    _apiClient = ApiClient(baseUrl: widget.serverBaseUrl);
    _screens = [
      DashboardScreen(
        apiClient: _apiClient,
        serverBaseUrl: widget.serverBaseUrl,
      ),
      LiveViewScreen(
        apiClient: _apiClient,
        serverBaseUrl: widget.serverBaseUrl,
      ),
      HistoryScreen(apiClient: _apiClient),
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
                  Navigator.of(context).pushReplacement(
                    MaterialPageRoute(builder: (_) => const _DiscoveryScreen()),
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
            label: 'Live View',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history_rounded),
            label: 'History',
          ),
        ],
      ),
    );
  }
}
