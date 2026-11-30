import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:split_paper/main.dart';
import 'package:split_paper/split_drawer.dart';
import 'package:split_paper/strings.dart';

import 'fake_account.dart';

Future<FakeAccount> openHome(WidgetTester tester, {Size size = const Size(800, 1600), FakeAccount? account}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final fake = account ?? FakeAccount();
  await fake.signIn();
  await tester.pumpWidget(SplitApp(home: Home(initial: splitState(), kit: fake.kit())));
  await tester.pump();
  await tester.pumpAndSettle();
  return fake;
}

Future<void> tapAndSettle(WidgetTester tester, Finder finder) async {
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

void main() {
  setUp(() async {
    FlutterSecureStorage.setMockInitialValues({});
    await splitLocale.choose(null);
  });
  tearDown(() => splitLocale.choose(null));

  testWidgets('Top bar: the avatar and New group on the left in that order, the name on the right, no tab bar',
      (tester) async {
    await openHome(tester);
    expect(find.byType(NavigationBar), findsNothing);
    expect(find.byType(BottomNavigationBar), findsNothing);
    expect(find.byType(SplitDrawer), findsNothing); // closed until asked
    expect(find.byTooltip('Open navigation menu'), findsNothing); // no hamburger
    final avatar = tester.getRect(find.byKey(const Key('you-avatar')));
    final plus = tester.getRect(find.byKey(const Key('new-group')));
    final logo = tester.getRect(find.byKey(const Key('bar-logo')));
    expect(avatar.right <= plus.left, isTrue);
    expect(plus.right < 400, isTrue); // the icons on the left half
    expect(logo.left > 600, isTrue); // the name on the right
    expect(logo.right, closeTo(800 - 16, 0.5));
    for (final target in [avatar, plus]) {
      expect(target.width, greaterThanOrEqualTo(48));
      expect(target.height, greaterThanOrEqualTo(48));
    }
    expect(tester.getSize(find.descendant(of: find.byKey(const Key('new-group')), matching: find.byType(Icon))).width, 26);
    expect(tester.getSize(find.byKey(const Key('account-avatar'))).width, 44); // the 36 px circle and its 4 px margin
    // the initial of the account's name
    expect(find.descendant(of: find.byKey(const Key('account-avatar')), matching: find.text('A')), findsOneWidget);
    // Split's own Home under the bar: the balance and the groups
    expect(find.text("You're owed\n26"), findsOneWidget);
    expect(find.text('Trip'), findsOneWidget);
    expect(find.text('2 users'), findsNWidgets(2));
    expect(find.text('1 payment'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('On a small phone (375 wide) the bar, the home and the drawer fit in every language', (tester) async {
    for (final language in kitLanguages) {
      await splitLocale.choose(language);
      await openHome(tester, size: const Size(375, 667));
      expect(tester.takeException(), isNull, reason: language);
      final plus = tester.getRect(find.byKey(const Key('new-group')));
      final logo = tester.getRect(find.byKey(const Key('bar-logo')));
      expect(plus.right <= logo.left, isTrue, reason: language);
      expect(logo.right <= 375, isTrue, reason: language);
      await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
      expect(tester.takeException(), isNull, reason: language);
      final drawer = tester.getRect(find.byKey(const Key('you-drawer')));
      expect(drawer.right < logo.left, isTrue, reason: language); // the name stays visible over it
      await tester.scrollUntilVisible(find.byKey(const Key('drawer-language-row')), 150,
          scrollable: find.descendant(of: find.byKey(const Key('you-drawer')), matching: find.byType(Scrollable)));
      await tapAndSettle(tester, find.byKey(const Key('drawer-language-row')));
      expect(tester.takeException(), isNull, reason: language);
      final en = tester.getRect(find.byKey(const Key('language-button-en')));
      final ro = tester.getRect(find.byKey(const Key('language-button-ro')));
      final phone = tester.getRect(find.byKey(const Key('language-button-phone')));
      expect(en.top, ro.top, reason: language); // two columns
      expect(phone.width, closeTo(ro.right - en.left, 0.5), reason: language); // Like the phone across both
      expect(phone.height, 48);
      expect(ro.right <= drawer.right, isTrue, reason: language);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('The drawer: the person, Account, Groups, Settings, the language; Log out and Delete account at the bottom',
      (tester) async {
    await openHome(tester);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    expect(find.byType(SplitDrawer), findsOneWidget);
    final drawer = tester.getRect(find.byKey(const Key('you-drawer')));
    expect(drawer.left, 0);
    expect(drawer.width, closeTo(800 - 16 - 112 - 12, 0.5)); // up to the name, with a gap
    expect(find.byKey(const Key('bar-logo')).hitTestable(), findsOneWidget); // the name stays visible, bright
    expect(find.text('Andrei'), findsOneWidget);
    expect(find.textContaining('andrei@example.test · confirmed'), findsOneWidget);
    const order = ['you-account', 'you-groups', 'you-settings', 'drawer-language', 'you-sign-out', 'you-delete'];
    final tops = [for (final key in order) tester.getTopLeft(find.byKey(Key(key))).dy];
    for (var i = 1; i < tops.length; i++) {
      expect(tops[i] > tops[i - 1], isTrue, reason: order[i]);
    }
    expect(tester.getRect(find.byKey(const Key('drawer-name'))).bottom < tops.first, isTrue);
    expect(tester.getRect(find.byKey(const Key('you-delete'))).bottom, closeTo(drawer.bottom, 4));
    // Delete account: small and dim, under Log out
    expect(tester.widget<TextButton>(find.byKey(const Key('you-delete'))).style?.textStyle?.resolve({})?.fontSize, 13);
    // Groups is Home itself: the drawer closes
    await tapAndSettle(tester, find.byKey(const Key('you-groups')));
    expect(find.byType(SplitDrawer), findsNothing);
    expect(find.byType(Home), findsOneWidget);
    // a tap on the name closes the drawer too
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('bar-logo')));
    expect(find.byType(SplitDrawer), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('Settings: nickname, notifications, appearance, report; no Log out and no language there', (tester) async {
    await openHome(tester);
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    await tapAndSettle(tester, find.byKey(const Key('you-settings')));
    expect(find.byKey(const Key('settings-page')), findsOneWidget);
    expect(find.text('@andrei ✎'), findsOneWidget);
    expect(find.byKey(const Key('settings-theme')), findsOneWidget);
    expect(find.textContaining('Log'), findsNothing);
    expect(find.textContaining('Language'), findsNothing);
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(find.byType(Home), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('A swipe from the left edge opens the drawer; New group opens the new group screen', (tester) async {
    await openHome(tester);
    await tester.dragFrom(const Offset(4, 800), const Offset(500, 0));
    await tester.pumpAndSettle();
    expect(find.byType(SplitDrawer), findsOneWidget);
    await tapAndSettle(tester, find.byKey(const Key('bar-logo')));
    await tapAndSettle(tester, find.byKey(const Key('new-group')));
    expect(find.byType(CreateGroup), findsOneWidget);
    expect(find.text('What is the group name?'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('Home and the drawer speak Romanian', (tester) async {
    await splitLocale.choose('ro');
    await openHome(tester);
    expect(find.byTooltip('Grup nou'), findsOneWidget);
    expect(find.text('Ți se datorează\n26'), findsOneWidget);
    expect(find.text('2 utilizatori'), findsNWidgets(2));
    await tapAndSettle(tester, find.byKey(const Key('you-avatar')));
    for (final words in ['Cont', 'Grupuri', 'Setări', 'Deconectează-te', 'Șterge contul']) {
      expect(find.text(words), findsOneWidget, reason: words);
    }
    await tester.pumpWidget(const SizedBox());
  });
}
