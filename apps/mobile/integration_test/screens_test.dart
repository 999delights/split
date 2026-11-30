import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:split_paper/account.dart';
import 'package:split_paper/main.dart';
import 'package:split_paper/strings.dart';

import '../test/fake_account.dart';

// Split's screens on the iPhone simulator with made-up data (test/fake_account.dart), as a DEV build shows them:
// Home, the drawer (language buttons open) and the kit's Account screen, in each language of LANGS. Each picture is
// saved by test_driver/integration_test.dart as build/screens/<screen>-<language>.png:
//   flutter drive --driver=test_driver/integration_test.dart --target=integration_test/screens_test.dart \
//     -d <simulator> --flavor dev --dart-define-from-file=config/development.json --dart-define=LANGS=en,ro
const _languages = String.fromEnvironment('LANGS', defaultValue: 'en');

Future<Widget> _screen(String shot) async {
  final fake = FakeAccount();
  await fake.signIn();
  final kit = fake.kit();
  return SplitApp(
      environment: 'development',
      home: switch (shot) {
        'account' => Builder(builder: (context) => splitAccountScreen(context, kit)),
        _ => Home(initial: splitState(), kit: kit, drawerOpen: shot == 'drawer', languageOpen: shot == 'drawer'),
      });
}

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  binding.framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;

  testWidgets('Home, drawer and Account in every language asked for', (tester) async {
    for (final language in _languages.split(',')) {
      await splitLocale.choose(language);
      for (final shot in ['home', 'drawer', 'account']) {
        await tester.pumpWidget(const SizedBox());
        await tester.pump();
        await tester.pumpWidget(await _screen(shot));
        final end = DateTime.now().add(const Duration(seconds: 3));
        while (DateTime.now().isBefore(end)) {
          await Future<void>.delayed(const Duration(milliseconds: 100));
          await tester.pump();
        }
        await binding.takeScreenshot('$shot-$language');
      }
    }
    await splitLocale.choose(null);
  }, timeout: const Timeout(Duration(minutes: 10)));
}
