import 'server_discovery_stub.dart'
    if (dart.library.io) 'server_discovery_io.dart';

class ServerDiscovery {
  /// Tìm IP của Server trong mạng LAN bằng UDP Broadcast.
  /// Trả về null nếu không tìm thấy (timeout) hoặc đang chạy trên Web.
  static Future<String?> discover() async {
    return await discoverServerIp();
  }
}
