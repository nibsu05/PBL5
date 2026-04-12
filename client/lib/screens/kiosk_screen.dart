import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:provider/provider.dart';

import '../services/websocket_service.dart';
import '../services/video_stream_service.dart';
import '../widgets/camera_card.dart';
import '../widgets/result_card.dart';
import 'mode_selection_screen.dart';

class KioskScreen extends StatelessWidget {
  final String serverBaseUrl;
  final String serverWsUrl;

  const KioskScreen({
    super.key,
    required this.serverBaseUrl,
    required this.serverWsUrl,
  });

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) {
            final ws = WebSocketService(wsUrl: serverWsUrl);
            ws.connect();
            return ws;
          },
        ),
        ChangeNotifierProvider(
          create: (_) {
            final videoWsUrl = serverWsUrl.replaceFirst('/stream', '/video_stream');
            final videoWs = VideoStreamService(wsUrl: videoWsUrl);
            videoWs.connect();
            return videoWs;
          },
        ),
      ],
      child: Scaffold(
        backgroundColor: const Color(0xFF0D0D1A),
        appBar: AppBar(
          backgroundColor: Colors.transparent,
          elevation: 0,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back),
            onPressed: () {
              Navigator.of(context).pushReplacement(
                MaterialPageRoute(
                  builder: (_) => ModeSelectionScreen(
                    serverBaseUrl: serverBaseUrl,
                    serverWsUrl: serverWsUrl,
                  ),
                ),
              );
            },
          ),
          title: const Text('Chế độ Học sinh'),
        ),
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(24.0),
            child: Consumer<WebSocketService>(
              builder: (context, ws, _) {
                final result = ws.latestResult;
                
                // Content elements
                final cameraWidget = ClipRRect(
                  borderRadius: BorderRadius.circular(24),
                  child: CameraCard(
                    cameraActive: true, 
                    snapshotUrl: result?.snapshotUrl,
                    serverBaseUrl: serverBaseUrl,
                  ),
                );

                final resultWidget = ResultCard(
                  result: result,
                  isLoading: false,
                  isKiosk: true,
                );

                final content = kIsWeb
                    ? Column(
                        children: [
                          const Text(
                            'Vui lòng đưa rác vào trước Camera',
                            style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: Colors.white),
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 24),
                          Expanded(flex: 2, child: cameraWidget),
                          const SizedBox(height: 24),
                          Expanded(flex: 3, child: resultWidget),
                          const SizedBox(height: 24),
                          _buildResetButton(ws),
                        ],
                      )
                    : Row(
                        children: [
                          Expanded(
                            flex: 5,
                            child: Column(
                              children: [
                                const Text(
                                  'Hướng camera vào rác',
                                  style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white),
                                ),
                                const SizedBox(height: 16),
                                Expanded(child: cameraWidget),
                                const SizedBox(height: 16),
                                _buildResetButton(ws),
                              ],
                            ),
                          ),
                          const SizedBox(width: 32),
                          Expanded(
                            flex: 4,
                            child: resultWidget,
                          ),
                        ],
                      );

                return content;
              },
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildResetButton(WebSocketService ws) {
    return SizedBox(
      width: double.infinity,
      height: 64,
      child: ElevatedButton.icon(
        onPressed: ws.isRecognizing ? null : () => ws.requestReset(),
        icon: ws.isRecognizing 
            ? const SizedBox(width: 28, height: 28, child: CircularProgressIndicator(strokeWidth: 3, color: Colors.white70))
            : const Icon(Icons.restart_alt_rounded, size: 28),
        label: Text(
          ws.isRecognizing ? 'Đang nhận diện...' : 'Nhận diện lại', 
          style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)
        ),
        style: ElevatedButton.styleFrom(
          backgroundColor: const Color(0xFF00C896),
          disabledBackgroundColor: const Color(0xFF00C896).withOpacity(0.5),
          foregroundColor: Colors.white,
          disabledForegroundColor: Colors.white70,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
          ),
        ),
      ),
    );
  }
}
