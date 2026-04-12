// Model cho kết quả nhận diện rác
class DetectionResult {
  final String id;
  final String label;
  final String labelDisplay;
  final double confidence;
  final double detectConfidence;
  final Map<String, double> probabilities;
  final DateTime timestamp;
  final String detectModel;
  final String classifyModel;
  final String? snapshotUrl;

  const DetectionResult({
    required this.id,
    required this.label,
    required this.labelDisplay,
    required this.confidence,
    required this.detectConfidence,
    required this.probabilities,
    required this.timestamp,
    this.detectModel = 'unknown',
    this.classifyModel = 'unknown',
    this.snapshotUrl,
  });

  factory DetectionResult.fromJson(Map<String, dynamic> json) {
    return DetectionResult(
      id: json['id']?.toString() ?? '',
      label: json['label'] ?? 'unknown',
      labelDisplay: json['label_display'] ?? json['label'] ?? 'unknown',
      confidence: (json['confidence'] ?? 0.0).toDouble(),
      detectConfidence: (json['detect_confidence'] ?? 0.0).toDouble(),
      probabilities: (json['probabilities'] as Map<String, dynamic>? ?? {})
          .map((k, v) => MapEntry(k, (v as num).toDouble())),
      timestamp: json['timestamp'] != null
          ? DateTime.tryParse(json['timestamp']) ?? DateTime.now()
          : DateTime.now(),
      detectModel: json['detect_model']?.toString() ?? 'unknown',
      classifyModel: json['classify_model']?.toString() ?? 'unknown',
      snapshotUrl: json['snapshot_url'],
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'label': label,
        'label_display': labelDisplay,
        'confidence': confidence,
        'detect_confidence': detectConfidence,
        'probabilities': probabilities,
        'detect_model': detectModel,
        'classify_model': classifyModel,
        'timestamp': timestamp.toIso8601String(),
        'snapshot_url': snapshotUrl,
      };

  // Màu theo nhãn
  static Map<String, int> get labelColors => {
        'recyclable': 0xFF00C896, // xanh lá
        'organic': 0xFFFF9500,   // cam
        'other': 0xFF8B8B9E,     // xám
      };

  int get color => labelColors[label] ?? 0xFF8B8B9E;

  // Icon theo nhãn
  static Map<String, String> get labelIcons => {
        'recyclable': '♻️',
        'organic': '🌿',
        'other': '🗑️',
      };

  String get icon => labelIcons[label] ?? '❓';

  String get confidencePercent =>
      '${(confidence * 100).toStringAsFixed(1)}%';

  @override
  String toString() => 'DetectionResult($label, ${confidencePercent})';
}

// Model thống kê
class DetectionStats {
  final int total;
  final Map<String, int> counts;
  final Map<String, double> percentages;

  const DetectionStats({
    required this.total,
    required this.counts,
    required this.percentages,
  });

  factory DetectionStats.fromJson(Map<String, dynamic> json) {
    return DetectionStats(
      total: json['total'] ?? 0,
      counts: (json['counts'] as Map<String, dynamic>? ?? {})
          .map((k, v) => MapEntry(k, (v as num).toInt())),
      percentages: (json['percentages'] as Map<String, dynamic>? ?? {})
          .map((k, v) => MapEntry(k, (v as num).toDouble())),
    );
  }

  factory DetectionStats.empty() => const DetectionStats(
        total: 0,
        counts: {'recyclable': 0, 'organic': 0, 'other': 0},
        percentages: {'recyclable': 0.0, 'organic': 0.0, 'other': 0.0},
      );
}
