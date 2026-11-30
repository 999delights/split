import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Where the package keeps its few values on the phone (the refresh token, the installation id, the language).
abstract class AppKitStore {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);
}

/// The phone's secure storage (Keychain / Keystore). The default.
class SecureStore implements AppKitStore {
  const SecureStore([this.storage = const FlutterSecureStorage()]);
  final FlutterSecureStorage storage;

  @override
  Future<String?> read(String key) => storage.read(key: key);

  @override
  Future<void> write(String key, String value) => storage.write(key: key, value: value);

  @override
  Future<void> delete(String key) => storage.delete(key: key);
}

/// Values in memory only: tests and the example app.
class MemoryStore implements AppKitStore {
  MemoryStore([Map<String, String>? values]) : values = values ?? {};
  final Map<String, String> values;

  @override
  Future<String?> read(String key) async => values[key];

  @override
  Future<void> write(String key, String value) async => values[key] = value;

  @override
  Future<void> delete(String key) async => values.remove(key);
}
