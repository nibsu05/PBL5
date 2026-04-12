import 'dart:io';

Future<String?> discoverServerIp() async {
  RawDatagramSocket? socket;
  try {
    socket = await RawDatagramSocket.bind(InternetAddress.anyIPv4, 0);
    socket.broadcastEnabled = true;

    final data = 'DISCOVER_PBL5_SERVER'.codeUnits;

    // Send broadcast to LAN
    socket.send(data, InternetAddress('255.255.255.255'), 8888);

    String? serverIp;

    // Wait up to 2 seconds for a response
    await for (final event in socket.timeout(const Duration(seconds: 2))) {
      if (event == RawSocketEvent.read) {
        final datagram = socket.receive();
        if (datagram != null) {
          final message = String.fromCharCodes(datagram.data);
          if (message == 'PBL5_SERVER_HERE') {
            serverIp = datagram.address.address;
            break;
          }
        }
      }
    }
    socket.close();
    return serverIp;
  } catch (e) {
    socket?.close();
    return null;
  }
}
