import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:split_paper/identity/app_auth.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final config =
      jsonDecode(File('config/production.ios.json').readAsStringSync())
          as Map<String, dynamic>;
  final dev =
      jsonDecode(File('config/development.json').readAsStringSync())
          as Map<String, dynamic>;
  final server = config['AUTH_GOOGLE_SERVER_CLIENT_ID'] as String;
  final ios = config['AUTH_GOOGLE_IOS_CLIENT_ID'] as String;
  const channel = MethodChannel('plugins.flutter.io/google_sign_in');
  setUp(() {
    debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
    FlutterSecureStorage.setMockInitialValues({});
  });
  tearDown(() {
    debugDefaultTargetPlatformOverride = null;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });
  test(
    'Production iOS callback and native client agree, separate from DEV',
    () {
      expect(server, isNot(dev['AUTH_GOOGLE_SERVER_CLIENT_ID']));
      expect(ios, isNot(dev['AUTH_GOOGLE_IOS_CLIENT_ID']));
      expect(config['APP_AUTH_V2'], 'true');
      final native = File(
        'ios/Flutter/GoogleProduction.xcconfig',
      ).readAsStringSync();
      expect(native, contains('IOS_CLIENT_ID = $ios'));
      expect(native, contains('SERVER_CLIENT_ID = $server'));
      expect(
        native,
        contains('REVERSED_CLIENT_ID = ${ios.split('.').reversed.join('.')}'),
      );
      for (final mode in ['Debug', 'Profile', 'Release']) {
        expect(
          File('ios/Flutter/$mode-prod.xcconfig').readAsStringSync(),
          contains('#include "GoogleProduction.xcconfig"'),
        );
        expect(
          File('ios/Flutter/$mode-dev.xcconfig').readAsStringSync(),
          isNot(contains('GoogleProduction.xcconfig')),
        );
      }
    },
  );
  test(
    'Native iOS Google gets production Web audience and forwards ID token, not auth code',
    () async {
      Map<dynamic, dynamic>? initialized;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
            if (call.method == 'init') {
              initialized = call.arguments as Map;
              return null;
            }
            if (call.method == 'signIn') {
              return {
                'id': 'synthetic-user',
                'email': 'test@example.invalid',
                'displayName': 'Test',
                'serverAuthCode': 'unused-synthetic-code',
              };
            }
            if (call.method == 'getTokens') {
              return {'idToken': 'synthetic-id-token'};
            }
            throw StateError('Unexpected Google call ${call.method}');
          });
      var calls = 0;
      final auth = AppAuth(
        product: 'split',
        baseUrl: 'https://identity.example.test',
        googleServerClientId: server,
        googleIosClientId: ios,
        deviceProvider: () async => {
          'id': 'test-installation',
          'platform': 'ios',
        },
        client: MockClient((request) async {
          calls++;
          expect(
            request.url.toString(),
            'https://identity.example.test/api/auth/google',
          );
          final body = jsonDecode(request.body) as Map;
          expect(body['id_token'], 'synthetic-id-token');
          expect(body.keys.toSet(), {'id_token', 'device'});
          return http.Response(
            jsonEncode({
              'access_token': 'synthetic-access',
              'refresh_token': 'synthetic-refresh',
              'expires_in': 600,
              'user': {'id': 'one'},
            }),
            200,
          );
        }),
      );
      addTearDown(auth.dispose);
      await auth.google();
      expect(initialized?['clientId'], ios);
      expect(initialized?['serverClientId'], server);
      expect(initialized?['forceCodeForRefreshToken'], false);
      expect(calls, 1);
      expect(auth.session?['user']['id'], 'one');
    },
  );
}
