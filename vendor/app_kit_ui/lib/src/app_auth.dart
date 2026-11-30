import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'device_identity.dart';
import 'store.dart';

/// An answer of the app_kit server that is an error: the HTTP status and the error code (e.g. invalid_credentials).
class AppAuthFailure implements Exception {
  const AppAuthFailure(this.status, this.code);
  final int status;
  final String code;
  @override
  String toString() => 'AppAuthFailure($status, $code)';
}

/// Google's sheet in the app: an identity token, or null when the person closed it. [fresh]: ask which account
/// again (a re-authentication must be at most 10 minutes old).
typedef GoogleTokenSheet = Future<String?> Function({bool fresh});

/// Apple's sheet in the app, bound to the server's [nonce] (the app passes sha256(nonce) to Apple): an identity
/// token, or null when the person closed it.
typedef AppleTokenSheet = Future<String?> Function(String nonce);

/// The phone's side of app_kit identity (/api/auth on the app's own server): sessions with a rotating refresh
/// token, Google/Apple sign-in through the app's own sheets, sign-in methods, phones, the account's language and
/// account deletion. Listeners hear about sign-in, sign-out and a pending deletion.
class AppAuth extends ChangeNotifier {
  AppAuth({
    required this.product,
    required this.baseUrl,
    http.Client? client,
    AppKitStore? store,
    Future<Map<String, dynamic>> Function()? deviceProvider,
    this.googleToken,
    this.appleToken,
  })  : client = client ?? http.Client(),
        store = store ?? const SecureStore() {
    this.deviceProvider = deviceProvider ?? () => DeviceIdentity.current(product, store: this.store);
  }

  /// The app's key prefix for what it stores (`{product}.auth.v2.{baseUrl}`).
  final String product;

  /// The app's server, e.g. https://api.example.com (without /api/auth).
  final String baseUrl;
  final http.Client client;
  final AppKitStore store;
  late final Future<Map<String, dynamic>> Function() deviceProvider;

  /// Null: the app does not offer that provider (no button anywhere).
  final GoogleTokenSheet? googleToken;
  final AppleTokenSheet? appleToken;

  Map<String, dynamic>? session;

  /// While a deletion is pending: {requested_at, purge_at, purge_date} (from a sign-in or /me).
  Map<String, dynamic>? deletion;
  Future<String?>? _refreshing;

  String get key => '$product.auth.v2.$baseUrl';
  bool get signedIn => session != null;
  Map<String, dynamic>? get user => session?['user'] is Map ? Map<String, dynamic>.from(session!['user'] as Map) : null;

  /// The providers this app offers, in the order the account screen lists them.
  List<String> get providers => [if (appleToken != null) 'apple', if (googleToken != null) 'google'];

  /// When the purge runs (null without a pending deletion).
  DateTime? get deletionDate {
    final purge = deletion?['purge_at'];
    return purge is num ? DateTime.fromMillisecondsSinceEpoch(purge.toInt() * 1000, isUtc: true) : null;
  }

  // ---- transport --------------------------------------------------------------------------------------------

  Future<Map<String, dynamic>> _send(String method, String path, Map<String, dynamic>? body, bool authorized) async {
    final token = authorized ? await accessToken() : null;
    if (authorized && token == null) throw const AppAuthFailure(401, 'invalid_session');
    final request = http.Request(method, Uri.parse('$baseUrl/api/auth$path'))
      ..headers['Content-Type'] = 'application/json';
    if (token != null) request.headers['Authorization'] = 'Bearer $token';
    if (body != null) request.body = jsonEncode(body);
    final response = await http.Response.fromStream(await client.send(request)).timeout(const Duration(seconds: 20));
    Map<String, dynamic> data;
    try {
      data = Map<String, dynamic>.from(jsonDecode(response.body) as Map);
    } catch (_) {
      throw AppAuthFailure(response.statusCode, 'unavailable');
    }
    if (response.statusCode >= 400) {
      throw AppAuthFailure(response.statusCode, data['error']?.toString() ?? 'unavailable');
    }
    return data;
  }

  /// POST `/api/auth{path}`.
  Future<Map<String, dynamic>> call(String path, Map<String, dynamic> body, {bool authorized = false}) =>
      _send('POST', path, body, authorized);

  /// GET `/api/auth{path}` (signed in).
  Future<Map<String, dynamic>> get(String path) => _send('GET', path, null, true);

  /// PUT `/api/auth{path}` (signed in).
  Future<Map<String, dynamic>> put(String path, Map<String, dynamic> body) => _send('PUT', path, body, true);

  // ---- sessions ---------------------------------------------------------------------------------------------

  /// Keeps a session answer (sign-in, refresh) and tells the listeners.
  Future<void> save(Map<String, dynamic> value) async {
    if (value['access_token'] is! String || value['refresh_token'] is! String || value['user'] is! Map) {
      throw const FormatException('Incomplete authentication response');
    }
    await store.write(key, value['refresh_token'] as String);
    session = {
      ...value,
      'expires_at': DateTime.now().millisecondsSinceEpoch + ((value['expires_in'] as num?)?.toInt() ?? 600) * 1000
    };
    deletion = value['account_deletion'] is Map ? Map<String, dynamic>.from(value['account_deletion'] as Map) : null;
    notifyListeners();
  }

  Future<String?> accessToken() async {
    final current = session;
    if (current != null && (current['expires_at'] as int) > DateTime.now().millisecondsSinceEpoch + 30000) {
      return current['access_token'] as String;
    }
    return _refreshing ??= _refresh().whenComplete(() => _refreshing = null);
  }

  /// Signs in again from the stored refresh token at the app's start; false when there is none (or it ended).
  Future<bool> restore() async => await accessToken() != null;

  Future<String?> _refresh() async {
    final refresh = await store.read(key);
    if (refresh == null) return null;
    // transport failures keep the refresh token, so an offline phone does not lose its account
    try {
      await save(await call('/refresh', {'refresh_token': refresh, 'device': await deviceProvider()}));
      return session!['access_token'] as String;
    } on AppAuthFailure catch (e) {
      if (e.status == 401 || e.code == 'account_unavailable') {
        await _forget();
        return null;
      }
      rethrow;
    }
  }

  Future<void> _forget() async {
    await store.delete(key);
    session = null;
    notifyListeners();
  }

  Future<void> login(String email, String password) async {
    await save(await call('/login', {'email': email.trim(), 'password': password, 'device': await deviceProvider()}));
  }

  Future<Map<String, dynamic>> register(String email, String password, String name) =>
      call('/register', {'email': email.trim(), 'password': password, 'name': name.trim()});

  Future<Map<String, dynamic>> forgotPassword(String email) => call('/forgot-password', {'email': email.trim()});

  Future<Map<String, dynamic>> resendVerification(String email) =>
      call('/resend-verification', {'email': email.trim()});

  Future<void> logout({bool allDevices = false}) async {
    final refresh = await store.read(key);
    if (refresh != null) {
      try {
        await call('/logout', {'refresh_token': refresh, 'all_devices': allDevices}, authorized: true);
      } on AppAuthFailure catch (e) {
        if (e.status != 401) rethrow;
      }
    }
    deletion = null;
    await _forget();
  }

  // ---- Google and Apple -------------------------------------------------------------------------------------

  /// Signs in (or, with [link], adds Google to the signed-in account; linking needs [proof]). False when the
  /// person closed Google's sheet.
  Future<bool> google({bool link = false, Map<String, dynamic>? proof}) async {
    final sheet = googleToken;
    if (sheet == null) throw StateError('This app does not offer Google sign-in');
    final idToken = await sheet(fresh: link);
    if (idToken == null) return false;
    final response = await call(link ? '/link/google' : '/google',
        {'id_token': idToken, 'device': await deviceProvider(), if (link && proof != null) ...proof},
        authorized: link);
    if (!link) await save(response);
    return true;
  }

  /// Signs in with Apple (or, with [link] and [proof], adds Apple to the signed-in account). False when the person
  /// closed Apple's sheet.
  Future<bool> apple({bool link = false, Map<String, dynamic>? proof}) async {
    final sheet = appleToken;
    if (sheet == null) throw StateError('This app does not offer Apple sign-in');
    final nonce = (await call('/challenge', {}))['nonce'] as String;
    final idToken = await sheet(nonce);
    if (idToken == null) return false;
    final response = await call(link ? '/link/apple' : '/apple',
        {'id_token': idToken, 'nonce': nonce, 'device': await deviceProvider(), if (link && proof != null) ...proof},
        authorized: link);
    if (!link) await save(response);
    return true;
  }

  /// Adds email and password sign-in; the address is kept once the link in the email is used.
  Future<Map<String, dynamic>> linkEmail(String email, String password, Map<String, dynamic> proof) =>
      call('/link/email', {'email': email.trim(), 'password': password, ...proof}, authorized: true);

  // Re-authentication before a change to how the account signs in (and before a deletion): its password, or a
  // fresh sign-in (at most 10 minutes old) with Google or Apple already on this account.
  static Map<String, dynamic> passwordProof(String password) => {'current_password': password};

  /// Google's sheet again for this account; null when the person closed it.
  Future<Map<String, dynamic>?> googleProof() async {
    final idToken = await googleToken?.call(fresh: true);
    return idToken == null
        ? null
        : {
            'proof': {'provider': 'google', 'id_token': idToken}
          };
  }

  /// Apple's sheet again for this account; null when the person closed it.
  Future<Map<String, dynamic>?> appleProof() async {
    final sheet = appleToken;
    if (sheet == null) return null;
    final nonce = (await call('/challenge', {}))['nonce'] as String;
    final idToken = await sheet(nonce);
    return idToken == null
        ? null
        : {
            'proof': {'provider': 'apple', 'id_token': idToken, 'nonce': nonce}
          };
  }

  // ---- the account ------------------------------------------------------------------------------------------

  /// GET /me: the user (with its language) and any pending deletion.
  Future<Map<String, dynamic>> me() async {
    final answer = await get('/me');
    if (session != null && answer['user'] is Map) session = {...session!, 'user': answer['user']};
    deletion = answer['account_deletion'] is Map ? Map<String, dynamic>.from(answer['account_deletion'] as Map) : null;
    notifyListeners();
    return answer;
  }

  /// {providers, emails, password_enabled, methods: [{method, added_at, last_used_at}]}
  Future<Map<String, dynamic>> methods() => call('/methods', {}, authorized: true);

  /// Removes google, apple or password (never the last one).
  Future<Map<String, dynamic>> unlink(String method, Map<String, dynamic> proof) =>
      call('/methods/$method/unlink', proof, authorized: true);

  /// {devices: [{id, platform, name, model, app_version, last_seen_at, signed_in, current}], other_sessions}
  Future<Map<String, dynamic>> devices() => get('/devices');

  /// Signs another phone out.
  Future<Map<String, dynamic>> revokeDevice(String id) => call('/devices/${Uri.encodeComponent(id)}/revoke', {}, authorized: true);

  /// The account's language on the server (push and email follow it); null = follow the phone.
  Future<void> setLocale(String? language) async {
    final answer = await put('/me/locale', {'locale': language});
    if (session != null && answer['user'] is Map) session = {...session!, 'user': answer['user']};
  }

  /// Asks to delete the account (with a re-authentication [proof]). The server ends every session, so the phone is
  /// signed out; [deletion] says when the purge runs. Signing in again during the 7 days shows it again.
  Future<Map<String, dynamic>> requestDeletion(Map<String, dynamic> proof) async {
    final answer = await call('/account/delete', proof, authorized: true);
    deletion = {
      'requested_at': answer['requested_at'],
      'purge_at': answer['purge_at'],
    };
    await store.delete(key);
    session = null;
    notifyListeners();
    return answer;
  }

  /// Keeps the account (signed in during the grace period).
  Future<void> cancelDeletion() async {
    await call('/account/delete/cancel', {}, authorized: true);
    deletion = null;
    notifyListeners();
  }

  @override
  void dispose() {
    client.close();
    super.dispose();
  }
}
