import 'package:split_paper/environment_banner.dart';
import 'package:split_paper/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// A screen that says how much status bar it was given, with a button that opens a dialog.
class _Probe extends StatelessWidget {
  const _Probe();

  @override
  Widget build(BuildContext context) => Scaffold(
      body: Column(children: [
        Text('top ${MediaQuery.of(context).padding.top}', key: const Key('probe')),
        TextButton(
            key: const Key('open-dialog'),
            onPressed: () => showDialog<void>(context: context, builder: (_) => const AlertDialog(content: Text('x'))),
            child: const Text('x')),
      ]));
}

Future<void> openApp(WidgetTester tester, String environment) async {
  tester.view.physicalSize = const Size(390, 844);
  tester.view.devicePixelRatio = 1;
  tester.view.padding = const FakeViewPadding(top: 47);
  addTearDown(tester.view.reset);
  await tester.pumpWidget(SplitApp(home: const _Probe(), environment: environment));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('Production shows no strip: the screen has the whole status bar', (tester) async {
    await openApp(tester, 'production');
    expect(find.byKey(const Key('environment-banner')), findsNothing);
    expect(find.textContaining('DEV'), findsNothing);
    expect(find.textContaining('STG'), findsNothing);
    expect(find.text('top 47.0'), findsOneWidget);
  });

  testWidgets('A build without APP_ENV counts as production', (tester) async {
    await openApp(tester, '');
    expect(find.byKey(const Key('environment-banner')), findsNothing);
  });

  testWidgets('DEV: a thin amber line under the status bar names the server; the app starts below it', (tester) async {
    await openApp(tester, 'development');
    expect(find.byKey(const Key('environment-banner')), findsOneWidget);
    expect(find.textContaining('DEV · '), findsOneWidget);
    final strip = tester.getRect(find.byKey(const Key('environment-banner')));
    expect(strip.top, 0);
    expect(strip.height, 47 + EnvironmentBanner.height);
    // the status bar keeps the app background; only the thin line under it is amber
    final app = tester.element(find.byKey(const Key('environment-banner')));
    expect(tester.widget<Material>(find.byKey(const Key('environment-banner'))).color,
        Theme.of(app).scaffoldBackgroundColor);
    final line = tester.getRect(find.byKey(const Key('environment-strip')));
    expect(line.top, 47);
    expect(line.height, EnvironmentBanner.height);
    expect(tester.widget<Container>(find.byKey(const Key('environment-strip'))).color, const Color(0xFFE6C27A));
    // the screen is laid out below it and is told there is no status bar left to avoid
    expect(tester.getTopLeft(find.byType(Scaffold)).dy, strip.bottom);
    expect(find.text('top 0.0'), findsOneWidget);
    // dialogs open under the strip too: it stays on top of everything
    await tester.tap(find.byKey(const Key('open-dialog')));
    await tester.pumpAndSettle();
    expect(find.byType(AlertDialog), findsOneWidget);
    expect(find.byKey(const Key('environment-banner')).hitTestable(at: Alignment.center), findsOneWidget);
  });

  testWidgets('Light theme: the status bar above the strip is white with dark icons', (tester) async {
    appearance.value = ThemeMode.light;
    addTearDown(() => appearance.value = ThemeMode.system);
    await openApp(tester, 'development');
    final region = tester.widget<AnnotatedRegion<SystemUiOverlayStyle>>(find.ancestor(
        of: find.byKey(const Key('environment-banner')), matching: find.byType(AnnotatedRegion<SystemUiOverlayStyle>)).first);
    expect(region.value.statusBarIconBrightness, Brightness.dark);
    expect(tester.widget<Material>(find.byKey(const Key('environment-banner'))).color, Colors.white);
  });

  testWidgets('Dark theme: the status bar above the strip is black with white icons', (tester) async {
    appearance.value = ThemeMode.dark;
    addTearDown(() => appearance.value = ThemeMode.system);
    await openApp(tester, 'development');
    final region = tester.widget<AnnotatedRegion<SystemUiOverlayStyle>>(find.ancestor(
        of: find.byKey(const Key('environment-banner')), matching: find.byType(AnnotatedRegion<SystemUiOverlayStyle>)).first);
    expect(region.value.statusBarIconBrightness, Brightness.light);
    expect(tester.widget<Material>(find.byKey(const Key('environment-banner'))).color, Colors.black);
  });

  testWidgets('STG: the staging server in sky blue', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(const MaterialApp(
        home: EnvironmentBanner(
            environment: 'staging', apiBaseUrl: 'https://staging-split-api.dddcreate.com', child: SizedBox())));
    expect(find.text('STG · staging-split-api.dddcreate.com'), findsOneWidget);
    expect(tester.widget<Container>(find.byKey(const Key('environment-strip'))).color, const Color(0xFF8AB4F8));
  });
}
