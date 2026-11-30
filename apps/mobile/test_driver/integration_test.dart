import 'dart:io';

import 'package:integration_test/integration_test_driver_extended.dart';

// The host side of integration_test/screens_test.dart: each picture the app takes lands in build/screens/<name>.png
// (relative to apps/mobile, where flutter drive runs).
Future<void> main() async {
  final out = Directory('build/screens');
  await out.create(recursive: true);
  await integrationDriver(onScreenshot: (String name, List<int> bytes, [Map<String, Object?>? args]) async {
    await File('${out.path}/$name.png').writeAsBytes(bytes);
    return true;
  });
}
