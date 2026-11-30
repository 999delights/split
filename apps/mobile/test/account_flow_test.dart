import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:split_paper/account.dart' as account;
import 'package:split_paper/main.dart';
import 'package:split_paper/split_drawer.dart';
import 'package:split_paper/strings.dart';

import 'fake_account.dart';

/// Home as the app shows it (SplitApp: the language follows the drawer), with the account of [fake].
Future<void> openHome(WidgetTester tester, FakeAccount fake) async {
  tester.view.physicalSize = const Size(800, 2400); // phone-tall: the whole account screen is built
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(SplitApp(home: Home(initial: splitState(), kit: fake.kit())));
  await tester.pump();
  await tester.pumpAndSettle();
}

Future<void> tapAndSettle(WidgetTester tester, Finder finder) async {
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

Finder accountScroll() => find.descendant(of: find.byType(AccountScreen), matching: find.byType(Scrollable)).first;

void main() {
  setUp(() async {
    FlutterSecureStorage.setMockInitialValues({});
    await splitLocale.choose(null);
  });
  tearDown(() => splitLocale.choose(null));

  testWidgets('The drawer\'s Account row opens the kit Account screen: methods, phones, Log out, then Delete account',
      (tester) async {
    final fake = FakeAccount();
    await fake.signIn();
    await openHome(tester, fake);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('you-account')));
    expect(find.byType(AccountScreen), findsOneWidget);
    expect(find.byType(SplitDrawer), findsNothing); // the drawer closed on the way
    expect(find.text('Andrei'), findsWidgets);
    expect(find.text('Sign in with'), findsOneWidget);
    expect(find.byKey(const Key('method-google')), findsOneWidget);
    expect(find.byKey(const Key('device-d-this')), findsOneWidget);
    // one place per function: the language is in the drawer, Split has no notifications
    expect(find.byKey(const Key('language-row')), findsNothing);
    expect(find.byKey(const Key('notifications-row')), findsNothing);
    expect(fake.seen.map((s) => s.$2), containsAll(['/methods', '/devices', '/me']));
    await tester.scrollUntilVisible(find.byKey(const Key('delete-account')), 300, scrollable: accountScroll());
    expect(tester.getTopLeft(find.byKey(const Key('log-out-row'))).dy <
        tester.getTopLeft(find.byKey(const Key('delete-account'))).dy, isTrue);
  });

  testWidgets('Removing a sign-in method asks "confirm it\'s you" first and sends the proof', (tester) async {
    final fake = FakeAccount();
    await fake.signIn();
    await openHome(tester, fake);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('you-account')));
    await tapAndSettle(tester, find.byKey(const Key('remove-google')));
    expect(find.byKey(const Key('confirm-sheet')), findsOneWidget);
    await tester.enterText(find.byKey(const Key('confirm-password')), 'a strong password!');
    await tapAndSettle(tester, find.byKey(const Key('confirm-button')));
    final unlink = fake.seen.lastWhere((s) => s.$2 == '/methods/google/unlink');
    expect(unlink.$3, {'current_password': 'a strong password!'});
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
  });

  testWidgets('Log out from the Account screen: asked in the kit sheet, then the welcome screen, nothing behind it',
      (tester) async {
    final fake = FakeAccount();
    await fake.signIn();
    await openHome(tester, fake);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('you-account')));
    final row = find.byKey(const Key('log-out-row'));
    await tester.scrollUntilVisible(row, 300, scrollable: accountScroll());
    await tapAndSettle(tester, row);
    await tapAndSettle(tester, find.byKey(const Key('log-out-cancel')));
    expect(find.byType(AccountScreen), findsOneWidget);
    expect(fake.auth.signedIn, isTrue);
    await tapAndSettle(tester, row);
    await tapAndSettle(tester, find.byKey(const Key('log-out-confirm')));
    expect(fake.seen.last.$2, '/logout');
    expect(fake.auth.signedIn, isFalse);
    expect(await fake.store.read(fake.auth.key), isNull);
    expect(find.byType(Welcome), findsOneWidget);
    expect(find.byType(Home), findsNothing);
    expect(find.byType(AccountScreen), findsNothing);
  });

  testWidgets('Log out from the drawer asks once, then the welcome screen', (tester) async {
    final fake = FakeAccount();
    await fake.signIn();
    await openHome(tester, fake);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('you-sign-out')));
    expect(find.text('Log out?'), findsOneWidget);
    await tapAndSettle(tester, find.byKey(const Key('drawer-log-out-cancel')));
    expect(find.byType(SplitDrawer), findsOneWidget); // still open, nothing done
    expect(fake.auth.signedIn, isTrue);
    await tapAndSettle(tester, find.byKey(const Key('you-sign-out')));
    await tapAndSettle(tester, find.byKey(const Key('drawer-log-out-confirm')));
    expect(fake.auth.signedIn, isFalse);
    expect(find.byType(Welcome), findsOneWidget);
    expect(find.byType(Home), findsNothing);
  });

  testWidgets('Delete account lists what Split deletes and keeps; after the request the phone is signed out',
      (tester) async {
    final fake = FakeAccount();
    await fake.signIn();
    await openHome(tester, fake);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tester.ensureVisible(find.byKey(const Key('you-delete')));
    await tapAndSettle(tester, find.byKey(const Key('you-delete')));
    expect(find.byType(DeleteAccountScreen), findsOneWidget);
    for (final line in [
      'Your account and every way to sign in',
      'Your link to your participants in each group',
      'Groups and their payments: they stay for the others in them',
    ]) {
      expect(find.text(line), findsOneWidget, reason: line);
    }
    await tester.ensureVisible(find.byKey(const Key('delete-my-account')));
    await tapAndSettle(tester, find.byKey(const Key('delete-my-account')));
    await tester.enterText(find.byKey(const Key('confirm-password')), 'a strong password!');
    await tapAndSettle(tester, find.byKey(const Key('confirm-button')));
    expect(fake.seen.last.$2, '/account/delete');
    expect(fake.seen.last.$3, {'current_password': 'a strong password!'});
    expect(fake.auth.signedIn, isFalse);
    expect(await fake.store.read(fake.auth.key), isNull);
    expect(find.byType(Welcome), findsOneWidget); // back at the welcome screen, nothing behind it
    expect(find.byType(Home), findsNothing);
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
  });

  testWidgets('Signing in during the 7 days shows the banner on Home; Cancel deletion keeps the account', (tester) async {
    final fake = FakeAccount()..deletionRequested = 1796040000;
    await fake.auth.login('andrei@example.test', 'a strong password!');
    await openHome(tester, fake);
    expect(find.byKey(const Key('deletion-banner')), findsOneWidget);
    expect(find.text('Your account will be deleted on 7 Dec 2026'), findsOneWidget);
    await tapAndSettle(tester, find.byKey(const Key('cancel-deletion')));
    expect(fake.seen.last.$2, '/account/delete/cancel');
    expect(find.byKey(const Key('deletion-banner')), findsNothing);
    expect(find.text('Trip'), findsOneWidget);
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
  });

  testWidgets('Choosing Română in the drawer changes the words at once and tells the server', (tester) async {
    final fake = FakeAccount();
    await fake.signIn();
    await openHome(tester, fake);
    // Home told the server the language this phone shows (English here)
    expect(fake.seen.where((s) => s.$2 == '/me/locale').map((s) => s.$3['locale']), ['en']);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    expect(find.text('Language: English · like the phone'), findsOneWidget);
    expect(find.byKey(const Key('drawer-language-buttons')), findsNothing);
    await tapAndSettle(tester, find.byKey(const Key('drawer-language-row')));
    for (final name in ['Like the phone', 'English', 'Română', 'Français', 'Deutsch', 'Español', 'Türkçe']) {
      expect(find.text(name), findsOneWidget, reason: name); // each under its own name, in full
    }
    expect(tester.getTopLeft(find.byKey(const Key('language-button-phone'))).dy <
        tester.getTopLeft(find.byKey(const Key('language-button-en'))).dy, isTrue); // Like the phone on top
    expect(tester.widget<Material>(find.byKey(const Key('language-button-phone'))).color, green);
    await tapAndSettle(tester, find.byKey(const Key('language-button-ro')));
    expect(fake.seen.last.$1, 'PUT');
    expect(fake.seen.last.$2, '/me/locale');
    expect(fake.seen.last.$3, {'locale': 'ro'});
    expect(find.text('Limbă: Română'), findsOneWidget);
    expect(find.byKey(const Key('drawer-language-buttons')), findsNothing);
    await tapAndSettle(tester, find.byKey(const Key('bar-logo')));
    expect(find.text('Ți se datorează\n26'), findsOneWidget);
    expect(await const FlutterSecureStorage().read(key: 'split.locale.v1'), 'ro');
    // like the phone again
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('drawer-language-row')));
    await tapAndSettle(tester, find.byKey(const Key('language-button-phone')));
    expect(splitLocale.choice, isNull);
    expect(fake.seen.last.$3, {'locale': 'en'});
    expect(find.text('Language: English · like the phone'), findsOneWidget);
  });

  test('The phone stays signed in across the update: the same keys as the app used before', () {
    expect(account.identity.product, 'split');
    expect(account.identity.key, 'split.auth.v2.${account.identity.baseUrl}');
    expect(account.identity.providers, ['apple', 'google']);
    expect(splitLocale.storageKey, 'split.locale.v1');
    expect(splitLocale.supported, ['en', 'ro', 'fr', 'de', 'es', 'tr']);
  });
}
