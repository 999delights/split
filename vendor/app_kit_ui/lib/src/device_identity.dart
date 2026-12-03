import 'dart:math';

import 'package:device_info_plus/device_info_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:package_info_plus/package_info_plus.dart';

import 'store.dart';

/// What the server stores about this phone at each sign-in: a random installation id kept on the phone under
/// `{product}.installation.id.v1`, the platform, the phone's name and model, and the app version.
class DeviceIdentity {
  static final Map<String, Future<Map<String, dynamic>>> _pending = {};

  /// The description for one app (product key prefix, e.g. the app's lower-case name). Read once per run.
  static Future<Map<String, dynamic>> current(String product, {AppKitStore store = const SecureStore()}) =>
      _pending[product] ??= _load(product, store);

  /// A new random installation id (UUID version 4).
  static String newId([Random? random]) {
    final source = random ?? Random.secure();
    final bytes = List<int>.generate(16, (_) => source.nextInt(256));
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    final h = bytes.map((v) => v.toRadixString(16).padLeft(2, '0')).join();
    return '${h.substring(0, 8)}-${h.substring(8, 12)}-${h.substring(12, 16)}-${h.substring(16, 20)}-${h.substring(20)}';
  }

  static Future<Map<String, dynamic>> _load(String product, AppKitStore store) async {
    final key = '$product.installation.id.v1';
    var id = await store.read(key);
    if (id == null) {
      id = newId();
      await store.write(key, id);
    }
    final platform = kIsWeb ? 'web' : defaultTargetPlatform.name.toLowerCase();
    var name = platform, model = platform;
    final info = DeviceInfoPlugin();
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.iOS) {
      final d = await info.iosInfo;
      name = d.name;
      model = d.utsname.machine;
    } else if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      final d = await info.androidInfo;
      name = '${d.manufacturer} ${d.model}';
      model = d.model;
    }
    final app = await PackageInfo.fromPlatform();
    return {'id': id, 'platform': platform, 'name': name, 'model': model, 'app_version': '${app.version}+${app.buildNumber}'};
  }
}
