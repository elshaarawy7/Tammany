import 'package:equatable/equatable.dart';

/// Represents a single offline first-aid entry from `first_aid_clean_rag.json`.
class FirstAidItem extends Equatable {
  const FirstAidItem({
    required this.id,
    required this.tag,
    required this.language,
    required this.specialty,
    required this.urgencyLevel,
    required this.question,
    required this.content,
    required this.sourceName,
    required this.sourceUrl,
    this.explicitDonts,
  });

  final String id;
  final String tag;
  final String language;
  final String specialty;
  final String urgencyLevel;
  final String question;
  final String content;
  final String sourceName;
  final String sourceUrl;
  final List<String>? explicitDonts;

  bool get isEmergency => urgencyLevel.trim().toLowerCase() == 'emergency';

  /// Parses [content] into clean step-by-step instructions.
  List<String> get steps => parseSteps(content);

  /// Returns explicit `donts` from JSON if provided, otherwise extracts
  /// cautionary/prohibition sentences from [content].
  List<String> get donts {
    if (explicitDonts != null && explicitDonts!.isNotEmpty) {
      return explicitDonts!;
    }
    return extractDonts(content);
  }

  factory FirstAidItem.fromJson(Map<String, dynamic> json) {
    final rawDonts = json['donts'];
    List<String>? parsedDonts;
    if (rawDonts is List) {
      parsedDonts = rawDonts
          .map((e) => e.toString().trim())
          .where((e) => e.isNotEmpty)
          .toList(growable: false);
    }

    return FirstAidItem(
      id: (json['id'] ?? '').toString(),
      tag: (json['tag'] ?? '').toString(),
      language: (json['language'] ?? '').toString(),
      specialty: (json['specialty'] ?? '').toString(),
      urgencyLevel: (json['urgency_level'] ?? '').toString(),
      question: (json['question'] ?? '').toString(),
      content: (json['content'] ?? '').toString(),
      sourceName: (json['source_name'] ?? '').toString(),
      sourceUrl: (json['source_url'] ?? '').toString(),
      explicitDonts: parsedDonts,
    );
  }

  /// Splits numbered steps (`1)`, `2)`, `3)` or `1.`, `2.`, `3.`) cleanly.
  static List<String> parseSteps(String rawContent) {
    final text = rawContent.trim();
    if (text.isEmpty) return const [];

    final numberedPattern = RegExp(r'(?:^|\s)\d+[)\.]\s*');
    final matches = numberedPattern.allMatches(text).toList();

    if (matches.isNotEmpty) {
      final result = <String>[];
      for (var i = 0; i < matches.length; i++) {
        final start = matches[i].end;
        final end = i + 1 < matches.length ? matches[i + 1].start : text.length;
        final step = text.substring(start, end).trim();
        if (step.isNotEmpty) {
          result.add(step);
        }
      }
      if (result.isNotEmpty) return result;
    }

    return text
        .split(RegExp(r'(?<=[.!?؟])\s+|\n+'))
        .map((s) => s.trim())
        .where((s) => s.isNotEmpty)
        .toList(growable: false);
  }

  /// Extracts cautionary / prohibition sentences from [rawContent] without
  /// altering the main [steps] list.
  static List<String> extractDonts(String rawContent) {
    final text = rawContent.trim();
    if (text.isEmpty) return const [];

    final warningPatterns = <RegExp>[
      RegExp(
        r'(?:لا\s*ت[^\s]*|تجنب|يُمنع|يمنع|لا\s*تفرك|لا\s*تثبّت|لا\s*تثبت|لا\s*تعطِ|لا\s*تعط|لا\s*تحاول|لا\s*ترجع|ممنوع|إياك)',
      ),
      RegExp(r"\b(?:do not|don't|avoid|never)\b", caseSensitive: false),
    ];

    final cleanedSteps = parseSteps(text);
    final sentences = <String>[];
    for (final step in cleanedSteps) {
      final parts = step.split(RegExp(r'(?<=[.!?؟؛;])\s+|\n+'));
      for (final part in parts) {
        final trimmed = part.trim();
        if (trimmed.isEmpty) continue;
        if (warningPatterns.any((pattern) => pattern.hasMatch(trimmed))) {
          if (!sentences.contains(trimmed)) {
            sentences.add(trimmed);
          }
        }
      }
    }
    return sentences;
  }

  /// Returns true if [query] matches `question`, `tag`, `specialty`, or `content`.
  bool matchesQuery(String query) {
    final normalized = query.trim().toLowerCase();
    if (normalized.isEmpty) return true;
    return question.toLowerCase().contains(normalized) ||
        tag.toLowerCase().contains(normalized) ||
        specialty.toLowerCase().contains(normalized) ||
        content.toLowerCase().contains(normalized);
  }

  @override
  List<Object?> get props => [
        id,
        tag,
        language,
        specialty,
        urgencyLevel,
        question,
        content,
        sourceName,
        sourceUrl,
        explicitDonts,
      ];
}
