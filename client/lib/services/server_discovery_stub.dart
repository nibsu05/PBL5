Future<String?> discoverServerIp() async {
  // Web does not support dart:io RawDatagramSocket.
  // We can't discover via UDP broadcast here.
  return null;
}
