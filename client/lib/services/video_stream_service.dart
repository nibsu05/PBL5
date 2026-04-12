import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'websocket_service.dart';

class VideoStreamService extends ChangeNotifier {
  WebSocketChannel? _channel;
  WebSocketStatus _status = WebSocketStatus.disconnected;
  Uint8List? _latestFrame;
  StreamSubscription? _sub;
  Timer? _reconnectTimer;

  final String wsUrl;
  int _reconnectAttempts = 0;
  final int maxReconnectAttempts = 20;

  VideoStreamService({required this.wsUrl});

  WebSocketStatus get status => _status;
  Uint8List? get latestFrame => _latestFrame;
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
    debugPrint('Switching Video WebSocket: $wsUrl');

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
    } catch (e) {
      debugPrint('Video WS connect error: $e');
      _setStatus(WebSocketStatus.error);
      _scheduleReconnect();
    }
  }

  void _onMessage(dynamic raw) {
    if (raw is Uint8List) {
      _latestFrame = raw;
      notifyListeners();
      return;
    }
    if (raw is List<int>) {
      _latestFrame = Uint8List.fromList(raw);
      notifyListeners();
      return;
    }
    debugPrint('Video WS: received non-binary data');
  }

  void _onDone() {
    debugPrint('Video WebSocket closed.');
    _channel = null;
    _setStatus(WebSocketStatus.disconnected);
    _scheduleReconnect();
  }

  void _onError(Object error) {
    debugPrint('Video WebSocket error: $error');
    _channel = null;
    _setStatus(WebSocketStatus.error);
    _scheduleReconnect();
  }

  void _scheduleReconnect() {
    _reconnectTimer?.cancel();
    if (_reconnectAttempts >= maxReconnectAttempts) {
      debugPrint('Video WS max reconnect attempts reached.');
      return;
    }

    _reconnectAttempts++;
    final delay = _reconnectAttempts > 5 ? 5 : 2;
    _reconnectTimer = Timer(Duration(seconds: delay), () {
      debugPrint('Reconnecting Video WebSocket (Attempt $_reconnectAttempts)...');
      connect();
    });
  }

  void _setStatus(WebSocketStatus s) {
    if (_status != s) {
      _status = s;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _reconnectTimer?.cancel();
    _disposeChannel();
    super.dispose();
  }
}
