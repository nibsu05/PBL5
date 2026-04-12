import 'package:flutter/material.dart';
import '../services/websocket_service.dart';

/// Badge hiển thị trạng thái kết nối server/camera/model
class StatusBadge extends StatelessWidget {
  final WebSocketStatus status;
  final bool serverOnline;

  const StatusBadge({
    super.key,
    required this.status,
    this.serverOnline = false,
  });

  @override
  Widget build(BuildContext context) {
    final (label, color, icon) = _getStatusInfo();
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: color.withOpacity(0.15),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.5)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _PulseDot(color: color, active: status == WebSocketStatus.connected),
          const SizedBox(width: 6),
          Text(
            '$icon $label',
            style: TextStyle(
              color: color,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }

  (String, Color, String) _getStatusInfo() {
    return switch (status) {
      WebSocketStatus.connected => ('Realtime', const Color(0xFF00C896), '●'),
      WebSocketStatus.connecting => ('Đang kết nối...', const Color(0xFFFF9500), '○'),
      WebSocketStatus.disconnected => ('Mất kết nối', const Color(0xFFFF4757), '●'),
      WebSocketStatus.error => ('Lỗi kết nối', const Color(0xFFFF4757), '✕'),
    };
  }
}

class _PulseDot extends StatefulWidget {
  final Color color;
  final bool active;

  const _PulseDot({required this.color, required this.active});

  @override
  State<_PulseDot> createState() => _PulseDotState();
}

class _PulseDotState extends State<_PulseDot>
    with SingleTickerProviderStateMixin {
  late AnimationController _ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 800),
    );
    if (widget.active) _ctrl.repeat(reverse: true);
  }

  @override
  void didUpdateWidget(_PulseDot old) {
    super.didUpdateWidget(old);
    if (widget.active && !_ctrl.isAnimating) {
      _ctrl.repeat(reverse: true);
    } else if (!widget.active && _ctrl.isAnimating) {
      _ctrl.stop();
    }
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _ctrl,
      builder: (_, __) => Container(
        width: 8,
        height: 8,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          color: widget.color.withOpacity(widget.active ? 0.5 + _ctrl.value * 0.5 : 0.5),
        ),
      ),
    );
  }
}

/// Badge trạng thái riêng từng component
class ComponentStatusRow extends StatelessWidget {
  final Map<String, dynamic>? healthData;

  const ComponentStatusRow({super.key, this.healthData});

  @override
  Widget build(BuildContext context) {
    final components = healthData?['components'] as Map<String, dynamic>?;

    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        _buildBadge(
          'Camera',
          components?['camera']?['running'] == true,
          '📷',
        ),
        _buildBadge(
          'YOLO',
          components?['detection_model']?['loaded'] == true,
          '🔍',
        ),
        _buildBadge(
          'EfficientNet',
          components?['classification_model']?['loaded'] == true,
          '🧠',
        ),
        _buildBadge(
          'Pipeline',
          components?['pipeline']?['running'] == true,
          '⚙️',
        ),
      ],
    );
  }

  Widget _buildBadge(String label, bool ok, String icon) {
    final color = ok ? const Color(0xFF00C896) : const Color(0xFFFF4757);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.4)),
      ),
      child: Text(
        '$icon $label ${ok ? "✓" : "✗"}',
        style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w600),
      ),
    );
  }
}
