import 'dart:convert';

import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:split_paper/account.dart';

/// Split's /api/auth (app_kit) as the phone sees it, with every request remembered.
class FakeAccount {
  FakeAccount({this.locale});
  String? locale;
  int? deletionRequested;
  final seen = <(String, String, Map<String, dynamic>)>[];

  Map<String, dynamic> get user =>
      {'id': 'u1', 'email': 'andrei@example.test', 'display_name': 'Andrei', 'status': 'active', 'locale': locale};

  Map<String, dynamic>? get deletion => deletionRequested == null
      ? null
      : {'requested_at': deletionRequested, 'purge_at': deletionRequested! + 7 * 86400, 'purge_date': ''};

  Map<String, dynamic> session() => {
        'access_token': 'access',
        'refresh_token': 'refresh',
        'expires_in': 600,
        'user': user,
        if (deletion != null) 'account_deletion': deletion,
      };

  http.Client client() => MockClient((request) async {
        final path = request.url.path.replaceFirst('/api/auth', '');
        final body =
            request.body.isEmpty ? <String, dynamic>{} : Map<String, dynamic>.from(jsonDecode(request.body) as Map);
        seen.add((request.method, path, body));
        return http.Response(jsonEncode(_answer(request.method, path, body)), 200,
            headers: {'content-type': 'application/json; charset=utf-8'});
      });

  Map<String, dynamic> _answer(String method, String path, Map<String, dynamic> body) {
    switch (path) {
      case '/me':
        return {'user': user, 'account_deletion': deletion};
      case '/me/locale':
        locale = body['locale'] as String?;
        return {'ok': true, 'user': user};
      case '/methods':
        return {
          'providers': ['google'],
          'emails': [
            {'email': 'andrei@example.test', 'verified': true}
          ],
          'password_enabled': true,
          'methods': [
            {'method': 'google', 'added_at': '2026-11-03T10:00:00Z', 'last_used_at': '2026-11-29T08:00:00Z'},
            {'method': 'password', 'added_at': '2026-10-01T10:00:00Z', 'last_used_at': '2026-11-30T08:00:00Z'},
          ],
        };
      case '/devices':
        return {
          'devices': [
            {
              'id': 'd-this',
              'platform': 'ios',
              'name': 'iPhone 15 Pro',
              'model': 'iPhone16,1',
              'app_version': '1.0.0+1',
              'last_seen_at': DateTime.now().toUtc().toIso8601String(),
              'signed_in': true,
              'current': true
            },
          ],
          'other_sessions': 0
        };
      case '/methods/google/unlink':
        return {'ok': true};
      case '/account/delete':
        deletionRequested = 1796040000;
        return {'ok': true, 'requested_at': deletionRequested, 'purge_at': deletionRequested! + 7 * 86400};
      case '/account/delete/cancel':
        deletionRequested = null;
        return {'ok': true, 'cancelled': true};
      case '/login':
      case '/refresh':
        return session();
      case '/logout':
        return {'ok': true};
    }
    return {'error': 'not_found'};
  }

  /// The account (app_kit) on this fake server, in Split's palette and lists; [store] holds the refresh token.
  late final store = MemoryStore();
  late final auth = AppAuth(
      product: 'split',
      baseUrl: 'https://split.test',
      client: client(),
      store: store,
      deviceProvider: () async => {'id': '00000000-0000-4000-8000-000000000001', 'platform': 'ios'},
      googleToken: ({bool fresh = false}) async => 'google-token');

  AppKit kit() => splitKit(auth);

  Future<void> signIn() => auth.save(session());
}

/// What GET /api/v1/state answers for Andrei: two groups, the first with Ana owing him.
Map<String, dynamic> splitState() => {
      'profile': {'nickname': 'andrei'},
      'groups': [
        {
          'id': 'g1',
          'name': 'Trip',
          'icon': 1,
          'color': 'Cgroup1',
          'currency': 'RON',
          'role': 'owner',
          'my_member_id': 'self',
          'created_at': '2026-11-20T10:00:00Z',
          'members': [
            {'id': 'self', 'name': 'Me'},
            {'id': 'ana', 'name': 'Ana'},
          ],
          'expenses': [
            {
              'id': 'e1',
              'name': 'Dinner',
              'amount': 5000,
              'payer': 'self',
              'shares': {'self': 2400, 'ana': 2600},
              'created': '2026-11-21T19:00:00Z',
            },
          ],
          'settlements': [],
          'balances': {'self': 2600, 'ana': -2600},
        },
        {
          'id': 'g2',
          'name': 'Flat',
          'icon': 2,
          'color': 'Cgroup2',
          'currency': 'RON',
          'role': 'member',
          'my_member_id': 'me2',
          'created_at': '2026-11-10T10:00:00Z',
          'members': [
            {'id': 'me2', 'name': 'Me'},
            {'id': 'dan', 'name': 'Dan'},
          ],
          'expenses': [],
          'settlements': [],
          'balances': {'me2': 0, 'dan': 0},
        },
      ],
    };
