import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:flutter/widgets.dart';

import 'strings/common.dart';
import 'strings/groups.dart';

// Every word Split shows, in the six languages of app_kit, the way the package keeps its own
// (vendor/app_kit_ui/lib/src/strings.dart): one hand-written table, key -> [en, ro, fr, de, es, tr], {name}
// placeholders filled by [tr]. The table is split by area (lib/strings/*.dart); a key lives in exactly one of them
// (a const map with a key twice does not compile). Names never translated: Split, split paper, Apple, Google.
// French speaks to the person with "vous", the other languages informally, like the package.

/// The language Split speaks: the person's choice (stored on the phone), else the phone's language when it is one of
/// the six, else English. The account screens of app_kit use the same object.
final splitLocale = AppKitLocale(storageKey: 'split.locale.v1');

const splitStrings = <String, List<String>>{
  ...commonStrings,
  ...groupStrings,
};

/// One of Split's words in the current language, with its {placeholders} filled.
String tr(String key, [Map<String, Object?> values = const {}]) {
  final texts = splitStrings[key];
  assert(texts != null, 'No Split string "$key" (lib/strings)');
  final index = kitLanguages.indexOf(splitLocale.current);
  var text = texts == null ? key : texts[index < 0 ? 0 : index];
  values.forEach((name, value) => text = text.replaceAll('{$name}', '$value'));
  return text;
}

/// A word with a number: "$key.one" for 1, "$key.other" otherwise; {n} is the number.
String trn(String key, num n, [Map<String, Object?> values = const {}]) =>
    tr(n == 1 ? '$key.one' : '$key.other', {'n': n, ...values});

/// A sentence with one coloured part: the words of [key] around {[slot]}, the slot drawn with [style]
/// ("How much was\n{name}?" with the name in purple). The order of the words follows the language.
List<InlineSpan> trSpans(String key, String slot, String value, {TextStyle? style, TextStyle? around}) {
  final text = tr(key);
  final at = text.indexOf('{$slot}');
  if (at < 0) return [TextSpan(text: text, style: around)];
  return [
    if (at > 0) TextSpan(text: text.substring(0, at), style: around),
    TextSpan(text: value, style: style),
    if (at + slot.length + 2 < text.length) TextSpan(text: text.substring(at + slot.length + 2), style: around),
  ];
}
