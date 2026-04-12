import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/video_stream_service.dart';

/// Card live camera feed placeholder — thực tế server stream MJPEG
/// Hiện tại: hiển thị trạng thái camera + icon animated
class CameraCard extends StatefulWidget {
  final bool cameraActive;
  final String? snapshotUrl;
  final String serverBaseUrl;

  const CameraCard({
    super.key,
    required this.cameraActive,
    this.snapshotUrl,
    required this.serverBaseUrl,
  });

  @override
  State<CameraCard> createState() => _CameraCardState();
}

class _CameraCardState extends State<CameraCard>
    with SingleTickerProviderStateMixin {
  late AnimationController _ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 2),
    )..repeat();
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<VideoStreamService>(
      builder: (context, videoStream, _) {
        final frame = videoStream.latestFrame;
        
        return Container(
          height: 200,
          width: double.infinity,
          decoration: BoxDecoration(
            color: const Color(0xFF0D0D1A),
            borderRadius: BorderRadius.circular(16),
            border: Border.all(
              color: widget.cameraActive
                  ? const Color(0xFF00C896).withOpacity(0.4)
                  : Colors.white.withOpacity(0.1),
            ),
          ),
          child: frame != null 
              ? _buildLiveVideo(frame)
              : (widget.snapshotUrl != null && widget.snapshotUrl!.isNotEmpty
                  ? _buildSnapshot()
                  : _buildPlaceholder()),
        );
      },
    );
  }

  Widget _buildLiveVideo(dynamic bytes) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(15),
      child: Stack(
        fit: StackFit.expand,
        children: [
          Image.memory(
            bytes,
            fit: BoxFit.contain,
            gaplessPlayback: true,
            errorBuilder: (_, __, ___) => _buildPlaceholder(),
          ),
          _buildCornerMarkers(),
          Positioned(
            top: 10,
            left: 10,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: Colors.redAccent.withOpacity(0.8),
                borderRadius: BorderRadius.circular(6),
              ),
              child: const Row(
                children: [
                  Icon(Icons.fiber_manual_record, color: Colors.white, size: 10),
                  SizedBox(width: 4),
                  Text(
                    'LIVE',
                    style: TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSnapshot() {
    final fullUrl = widget.snapshotUrl!.startsWith('http')
        ? widget.snapshotUrl!
        : '${widget.serverBaseUrl}${widget.snapshotUrl}';

    return ClipRRect(
      borderRadius: BorderRadius.circular(15),
      child: Stack(
        fit: StackFit.expand,
        children: [
          Image.network(
            fullUrl,
            fit: BoxFit.contain,
            errorBuilder: (_, __, ___) => _buildPlaceholder(),
          ),
          // Overlay: corner markers
          _buildCornerMarkers(),
          // Live badge
          Positioned(
            top: 10,
            left: 10,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: Colors.black.withOpacity(0.7),
                borderRadius: BorderRadius.circular(6),
              ),
              child: const Text(
                '● LAST CAPTURE',
                style: TextStyle(color: Color(0xFF00C896), fontSize: 10),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPlaceholder() {
    return Stack(
      children: [
        // Scanning animation
        if (widget.cameraActive)
          AnimatedBuilder(
            animation: _ctrl,
            builder: (_, __) => Positioned(
              top: _ctrl.value * 180,
              left: 0,
              right: 0,
              child: Container(
                height: 2,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [
                      Colors.transparent,
                      const Color(0xFF00C896).withOpacity(0.6),
                      Colors.transparent,
                    ],
                  ),
                ),
              ),
            ),
          ),
        _buildCornerMarkers(),
        Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(
                widget.cameraActive ? Icons.videocam : Icons.videocam_off,
                color: widget.cameraActive
                    ? const Color(0xFF00C896)
                    : Colors.white24,
                size: 40,
              ),
              const SizedBox(height: 8),
              Text(
                widget.cameraActive ? 'Camera đang chạy' : 'Camera chưa kết nối',
                style: TextStyle(
                  color: Colors.white.withOpacity(0.4),
                  fontSize: 13,
                ),
              ),
              if (widget.cameraActive)
                Text(
                  'Snapshot xuất hiện sau khi nhận diện',
                  style: TextStyle(
                    color: Colors.white.withOpacity(0.25),
                    fontSize: 11,
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildCornerMarkers() {
    const color = Color(0xFF00C896);
    const size = 16.0;
    const thickness = 2.0;
    return Stack(
      children: [
        // Top-left
        Positioned(top: 12, left: 12, child: _Corner(color: color, size: size, thickness: thickness, rotate: 0)),
        // Top-right
        Positioned(top: 12, right: 12, child: _Corner(color: color, size: size, thickness: thickness, rotate: 90)),
        // Bottom-left
        Positioned(bottom: 12, left: 12, child: _Corner(color: color, size: size, thickness: thickness, rotate: 270)),
        // Bottom-right
        Positioned(bottom: 12, right: 12, child: _Corner(color: color, size: size, thickness: thickness, rotate: 180)),
      ],
    );
  }
}

class _Corner extends StatelessWidget {
  final Color color;
  final double size;
  final double thickness;
  final int rotate;

  const _Corner({
    required this.color,
    required this.size,
    required this.thickness,
    required this.rotate,
  });

  @override
  Widget build(BuildContext context) {
    return RotatedBox(
      quarterTurns: rotate ~/ 90,
      child: CustomPaint(
        size: Size(size, size),
        painter: _CornerPainter(color: color, thickness: thickness),
      ),
    );
  }
}

class _CornerPainter extends CustomPainter {
  final Color color;
  final double thickness;

  _CornerPainter({required this.color, required this.thickness});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..strokeWidth = thickness
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    canvas.drawLine(Offset(0, size.height), Offset(0, 0), paint);
    canvas.drawLine(Offset(0, 0), Offset(size.width, 0), paint);
  }

  @override
  bool shouldRepaint(_) => false;
}
