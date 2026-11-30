import 'dart:io';

import 'package:split_paper/strings.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';

/// Words a screen may show as they are, in every language: names and units.
const allowed = {'split paper', 'Split', 'Apple', 'Google'};

final _placeholder = RegExp(r'\{(\w+)\}');

/// Where a widget shows a string directly: Text(...), SelectableText(...) and the usual text properties.
final _shown = RegExp(r'(?:\bText|\bSelectableText)\(\s*|\b(?:tooltip|hintText|labelText|helperText|semanticLabel|title|label|subtitle):\s*');

/// The plain words of the string literal starting at [i] (its interpolations left out) and where it ends.
(String, int) literalAt(String s, int i) {
  final quote = s[i++];
  final out = StringBuffer();
  while (i < s.length) {
    final c = s[i];
    if (c == '\\') {
      out.write(s.substring(i, i + 2 > s.length ? s.length : i + 2));
      i += 2;
    } else if (c == r'$' && i + 1 < s.length && s[i + 1] == '{') {
      i += 2;
      var depth = 1;
      while (i < s.length && depth > 0) {
        if (s[i] == "'" || s[i] == '"') {
          i = literalAt(s, i).$2;
          continue;
        }
        if (s[i] == '{') depth++;
        if (s[i] == '}') depth--;
        i++;
      }
      out.write(' ');
    } else if (c == r'$') {
      i++;
      while (i < s.length && RegExp(r'\w').hasMatch(s[i])) {
        i++;
      }
      out.write(' ');
    } else if (c == quote) {
      return (out.toString(), i + 1);
    } else {
      out.write(c);
      i++;
    }
  }
  return (out.toString(), i);
}

void main() {
  test('Every Split word is in the six languages, with the same placeholders', () {
    for (final entry in splitStrings.entries) {
      expect(entry.value.length, 6, reason: entry.key);
      final english = _placeholder.allMatches(entry.value.first).map((m) => m[1]).toSet();
      for (final text in entry.value) {
        expect(text.trim(), isNotEmpty, reason: entry.key);
        expect(_placeholder.allMatches(text).map((m) => m[1]).toSet(), english, reason: '${entry.key}: $text');
      }
    }
  });

  test('No screen shows an English sentence of its own: every word goes through lib/strings', () {
    final found = <String>[];
    for (final file in Directory('lib').listSync(recursive: true).whereType<File>()) {
      if (!file.path.endsWith('.dart') || file.path.replaceAll('\\', '/').contains('lib/strings')) continue;
      final source = file.readAsStringSync();
      for (final match in _shown.allMatches(source)) {
        final at = match.end;
        if (at >= source.length || (source[at] != "'" && source[at] != '"')) continue;
        final words = literalAt(source, at).$1.trim();
        if (!RegExp(r'[A-Za-z]{2,}').hasMatch(words) || allowed.contains(words)) continue;
        found.add('${file.path}: $words');
      }
    }
    expect(found, isEmpty, reason: 'Put these in lib/strings and use tr():\n${found.join('\n')}');
  });

  test('The words follow the chosen language; the phone language is the default', () async {
    TestWidgetsFlutterBinding.ensureInitialized();
    FlutterSecureStorage.setMockInitialValues({});
    await splitLocale.choose(null);
    expect(splitLocale.current, 'en'); // the test phone speaks English
    expect(tr('group.name_question'), 'What is the group name?');
    expect(trn('home.users', 1), '1 user');
    for (final (language, words) in [
      ('ro', 'Cum se numește grupul?'),
      ('fr', 'Quel est le nom du groupe ?'),
      ('de', 'Wie heißt die Gruppe?'),
      ('es', '¿Cómo se llama el grupo?'),
      ('tr', 'Grubun adı ne?'),
    ]) {
      await splitLocale.choose(language);
      expect(tr('group.name_question'), words);
    }
    expect(trn('home.payments', 3), '3 ödeme');
    await splitLocale.choose(null);
  });
}
