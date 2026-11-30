import 'dart:ui' show Locale, PlatformDispatcher;

import 'package:flutter/foundation.dart';

import 'store.dart';
import 'strings.dart';

/// The language the app speaks: the person's choice, or the phone's language when it is one of the six (else
/// English). The package's screens use it, and the app uses it for its own words too ([pick], [current]); it notifies
/// its listeners when the language changes.
class AppKitLocale extends ChangeNotifier {
  AppKitLocale({
    AppKitStore? store,
    List<String>? phoneLanguages,
    this.storageKey = 'app_kit.locale.v1',
    this.supported = kitLanguages,
  })  : store = store ?? const SecureStore(),
        _phoneLanguages = phoneLanguages;

  final AppKitStore store;
  final String storageKey;
  final List<String> supported;
  final List<String>? _phoneLanguages;
  String? _choice;

  /// The person's own choice; null = like the phone.
  String? get choice => _choice;

  /// The phone's languages in its order of preference (language codes).
  List<String> get phoneLanguages =>
      _phoneLanguages ?? [for (final l in PlatformDispatcher.instance.locales) l.languageCode];

  /// The first of the phone's languages the app speaks, else English.
  String get phone => phoneLanguages.firstWhere(supported.contains, orElse: () => 'en');

  /// The language shown now.
  String get current => _choice ?? phone;

  /// For MaterialApp.locale.
  Locale get flutterLocale => Locale(current);

  /// Reads the stored choice (call once at start).
  Future<void> load() async {
    final stored = await store.read(storageKey);
    final next = supported.contains(stored) ? stored : null;
    if (next != _choice) {
      _choice = next;
      notifyListeners();
    }
  }

  /// Stores a choice on the phone (null = like the phone again) and tells the listeners.
  Future<void> choose(String? language) async {
    if (language != null && !supported.contains(language)) {
      throw ArgumentError.value(language, 'language');
    }
    if (language == null) {
      await store.delete(storageKey);
    } else {
      await store.write(storageKey, language);
    }
    _choice = language;
    notifyListeners();
  }

  /// One of the package's words in the current language, with its {placeholders} filled.
  String t(String key, [Map<String, Object?> values = const {}]) {
    final texts = kitStrings[key];
    var text = texts == null ? key : texts[_index(current)];
    values.forEach((name, value) => text = text.replaceAll('{$name}', '$value'));
    return text;
  }

  /// The app's own words: {'en': ..., 'ro': ...}; English (or the first given) when the current language is missing.
  String pick(Map<String, String> texts) => texts[current] ?? texts['en'] ?? (texts.isEmpty ? '' : texts.values.first);

  /// What the server's error code means, for the person.
  String error(String code) => kitStrings.containsKey('error.$code') ? t('error.$code') : t('error.generic');

  /// A language in its own words.
  String name(String language) => languageNames[language] ?? language;

  /// "3 Nov 2026" in the current language.
  String date(DateTime value) {
    final local = value.toLocal();
    final months = kitMonths[current] ?? kitMonths['en']!;
    final month = months[local.month - 1];
    return current == 'de' ? '${local.day}. $month ${local.year}' : '${local.day} $month ${local.year}';
  }

  /// "today", "yesterday", "3 days ago", or the date for anything older than a month.
  String when(DateTime value, {DateTime? now}) {
    final today = _day(now ?? DateTime.now());
    final days = today.difference(_day(value.toLocal())).inDays;
    if (days <= 0) return t('today');
    if (days == 1) return t('yesterday');
    if (days < 31) return t('days_ago', {'n': days});
    return date(value);
  }

  static DateTime _day(DateTime value) => DateTime(value.year, value.month, value.day);

  int _index(String language) {
    final index = kitLanguages.indexOf(language);
    return index < 0 ? 0 : index;
  }
}
