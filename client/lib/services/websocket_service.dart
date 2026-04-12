import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import '../models/detection_result.dart';

enum WebSocketStatus { disconnected, connecting, connected, error }

class WebSocketService extends ChangeNotifier {
  WebSocketChannel? _channel;
  WebSocketStatus _status = WebSocketStatus.disconnected;
  DetectionResult? _latestResult;
  Map<String, dynamic>? _pipelineStatus;
  StreamSubscription? _sub;
  Timer? _reconnectTimer;
  Timer? _pingTimer;

  bool get isRecognizing => _latestResult == null;

  final String wsUrl;
  final VoidCallback? onServerLost;
  int _reconnectAttempts = 0;
  final int maxReconnectAttempts = 6;

  WebSocketService({required this.wsUrl, this.onServerLost});

  WebSocketStatus get status => _status;
  DetectionResult? get latestResult => _latestResult;
  Map<String, dynamic>? get pipelineStatus => _pipelineStatus;
  bool get isConnected => _status == WebSocketStatus.connected;

  void _disposeChannel() {
    _sub?.cancel();
    _sub = null;
    _channel?.sink.close();
    _channel = null;
  }

  void connect() {
    if (_status == WebSocketStatus.connected ||
        _status == WebSocketStatus.connecting) {
      return;
    }

    _setStatus(WebSocketStatus.connecting);
    debugPrint('Connecting WebSocket: $wsUrl');

    try {
      _disposeChannel();
      _channel = WebSocketChannel.connect(Uri.parse(wsUrl));
      _sub = _channel!.stream.listen(
        _onMessage,
        onDone: _onDone,
        onError: _onError,
        cancelOnError: false,
      );
      _setStatus(WebSocketStatus.connected);
      _reconnectAttempts = 0;
      _startPing();
    } catch (e) {
      debugPrint('WebSocket connect error: $e');
      _setStatus(WebSocketStatus.error);
      _scheduleReconnect();
    }
  }

  void _onMessage(dynamic raw) {
    try {
      final msg = json.decode(raw as String) as Map<String, dynamic>;
      final type = msg['type'] as String?;

      switch (type) {
        case 'new_result':
        case 'initial':
          final data = msg['data'] as Map<String, dynamic>?;
          if (data != null) {
            _latestResult = DetectionResult.fromJson(data);
            notifyListeners();
          }
          break;
        case 'status':
          final data = msg['data'] as Map<String, dynamic>?;
          if (data != null) {
            _pipelineStatus = data;
            notifyListeners();
          }
          break;
        case 'reset_ack':
          _latestResult = null;
          notifyListeners();
          break;
        case 'pong':
        case 'heartbeat':
          break;
        default:
          debugPrint('WS unknown type: $type');
      }
    } catch (e) {
      debugPrint('WS parse error: $e');
    }
  }

  void _onDone() {
    debugPrint('WebSocket closed.');
    _channel = null;
    _setStatus(WebSocketStatus.disconnected);
    _stopPing();
    _scheduleReconnect();
  }

  void _onError(Object error) {
    debugPrint('WebSocket error: $error');
    _channel = null;
    _setStatus(WebSocketStatus.error);
    _stopPing();
    _scheduleReconnect();
  }

  void _startPing() {
    _pingTimer?.cancel();
    _pingTimer = Timer.periodic(const Duration(seconds: 20), (_) {
      _send({
        'type': 'ping',
        'timestamp': DateTime.now().millisecondsSinceEpoch,
      });
    });
  }

  void _stopPing() {
    _pingTimer?.cancel();
    _pingTimer = null;
  }

  void _scheduleReconnect() {
    _reconnectTimer?.cancel();
    if (_reconnectAttempts >= maxReconnectAttempts) {
      debugPrint('Server entirely lost after $_reconnectAttempts attempts.');
      onServerLost?.call();
      return;
    }

    _reconnectAttempts++;
    _reconnectTimer = Timer(const Duration(seconds: 5), () {
      debugPrint('Reconnecting WebSocket (Attempt $_reconnectAttempts)...');
      connect();
    });
  }

  void _send(Map<String, dynamic> msg) {
    try {
      _channel?.sink.add(json.encode(msg));
    } catch (_) {}
  }

  void requestReset() {
    if (isRecognizing) return;

    _latestResult = null;
    notifyListeners();
    
    _send({'type': 'reset'});
  }

  void _setStatus(WebSocketStatus s) {
    _status = s;
    notifyListeners();
  }

  @override
  void dispose() {
    _reconnectTimer?.cancel();
    _pingTimer?.cancel();
    _disposeChannel();
    super.dispose();
  }
}
