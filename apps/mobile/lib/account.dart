import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:flutter/material.dart';

import 'app_config.dart';
import 'main.dart' show Welcome, appearance;
import 'sign_in_sheets.dart';
import 'strings.dart';

/// The Split account on this phone: app_kit's client of /api/auth. It keeps the refresh token under
/// `split.auth.v2.<server>` and the installation id under split.installation.id.v1, the keys the app used before, so a
/// phone stays signed in across the update.
final identity = AppAuth(product: 'split', baseUrl: apiBase, googleToken: googleSheet, appleToken: appleSheet);

/// Split's colours for the kit's screens in its dark theme: black like Split's dark theme, its green.
const splitPalette = AppKitPalette(
  background: Colors.black,
  card: Color(0xFF1C1C1E),
  field: Color(0xFF2C2C2E),
  text: Colors.white,
  grey: Color(0xFF8E8E93),
  dim: Color(0xFF48484A),
  accent: Color(0xFF2BC653),
  onAccent: Colors.white,
  red: Color(0xFFFF453A),
  amber: Color(0xFFFFB340),
  radius: 15,
);

/// The same screens in Split's light theme: white like Split's light screens, iOS greys, the same green.
const splitLightPalette = AppKitPalette(
  background: Colors.white,
  card: Color(0xFFF2F2F7),
  field: Color(0xFFE5E5EA),
  text: Colors.black,
  grey: Color(0xFF6C6C70),
  dim: Color(0xFFC7C7CC),
  accent: Color(0xFF2BC653),
  onAccent: Colors.white,
  red: Color(0xFFFF3B30),
  amber: Color(0xFFFF9500),
  radius: 15,
  brightness: Brightness.light,
);

/// What Split looks like now: its Appearance setting, else the phone's.
Brightness splitBrightness() => switch (appearance.value) {
      ThemeMode.light => Brightness.light,
      ThemeMode.dark => Brightness.dark,
      ThemeMode.system => WidgetsBinding.instance.platformDispatcher.platformBrightness,
    };

/// Split's account screens are app_kit's (vendor/app_kit_ui) in Split's colours. The drawer's Account row opens the
/// Account screen (sign-in methods, phones, Log out, Delete account); the language is only in the drawer, and Split
/// has no notifications yet, so the kit gets neither (one place per function).
AppKit splitKit(AppAuth auth) => AppKit(
      auth: auth,
      locale: splitLocale,
      palette: splitPalette,
      lightPalette: splitLightPalette,
      brightnessOf: splitBrightness,
      appName: 'Split',
      onSignedOut: signedOut,
      deletedItems: (_) => [tr('account.deleted.account'), tr('account.deleted.members')],
      keptItems: (_) => [tr('account.kept.groups')],
    );

/// The app's account (the one the screens use outside tests); none in a build without Split accounts.
final AppKit? kit = useApplicationIdentity ? splitKit(identity) : null;

/// The welcome screen, nothing behind it.
void _toWelcome(NavigatorState navigator) =>
    navigator.pushAndRemoveUntil(MaterialPageRoute<void>(builder: (_) => const Welcome()), (_) => false);

/// After the account asked to be deleted the server ended every session: the phone forgets what it kept and goes to
/// the welcome screen. Signing in again during the 7 days shows the date and Cancel deletion on the home.
Future<void> signedOut(BuildContext context) async {
  final navigator = Navigator.of(context);
  _toWelcome(navigator);
}

/// The one way out, for the drawer and for the Account screen (both ask first): the account is signed out on this
/// phone and the welcome screen comes, nothing behind it.
Future<void> signOutHere(NavigatorState navigator, AppKit? kit) async {
  try {
    await kit?.auth.logout();
  } catch (_) {
    // offline: the server forgets this phone's session when it expires; the phone forgets it now
  }
  _toWelcome(navigator);
}

/// Log out from the drawer: asked once in the kit's words, then [signOutHere].
Future<void> logOut(BuildContext context, AppKit? kit) async {
  final navigator = Navigator.of(context);
  final l = splitLocale;
  final sure = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
              // the kit's log_out_text speaks of notifications, which Split does not have: the question alone
              title: Text(l.t('log_out_title')),
              actions: [
                TextButton(
                    key: const Key('drawer-log-out-cancel'),
                    onPressed: () => Navigator.pop(dialog, false),
                    child: Text(tr('common.cancel'))),
                TextButton(
                    key: const Key('drawer-log-out-confirm'),
                    style: TextButton.styleFrom(foregroundColor: splitPalette.red),
                    onPressed: () => Navigator.pop(dialog, true),
                    child: Text(l.t('log_out'))),
              ]));
  if (sure != true) return;
  await signOutHere(navigator, kit);
}

/// The kit's Account screen as Split opens it: no Language row (it lives in the drawer), no Notifications row (Split
/// has none yet), Log out at the bottom (the kit asks, then [signOutHere]), the small Delete account under it.
Widget splitAccountScreen(BuildContext routeContext, AppKit kit) =>
    AccountScreen(kit: kit, onLanguage: null, onLogOut: () => signOutHere(Navigator.of(routeContext), kit));
