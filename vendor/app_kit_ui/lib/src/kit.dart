import 'package:flutter/widgets.dart';

import 'app_auth.dart';
import 'locale.dart';
import 'palette.dart';

/// Everything the account screens need from the app, built once by the app: its auth client, its language, its
/// colours, its name, and the few places where the app's own screens come in.
class AppKit {
  AppKit({
    required this.auth,
    required this.locale,
    required AppKitPalette palette,
    this.lightPalette,
    this.brightnessOf,
    required this.appName,
    this.photoUrl,
    this.onNotifications,
    this.onSignedOut,
    List<String> Function(AppKitLocale locale)? deletedItems,
    List<String> Function(AppKitLocale locale)? keptItems,
  })  : darkPalette = palette,
        deletedItems = deletedItems ?? ((_) => const []),
        keptItems = keptItems ?? ((_) => const []);

  final AppAuth auth;
  final AppKitLocale locale;
  /// The app's colours for its dark look (or its only look).
  final AppKitPalette darkPalette;

  /// The app's colours for its light look, for apps that have one (0.2.2). Without it every screen is dark.
  final AppKitPalette? lightPalette;

  /// Which look the app shows right now (its theme setting, else the phone's), asked each time a screen is built.
  final Brightness Function()? brightnessOf;

  /// The colours the screens are drawn with now: the light palette while the app looks light, else the dark one.
  AppKitPalette get palette =>
      lightPalette != null && brightnessOf?.call() == Brightness.light ? lightPalette! : darkPalette;

  /// Shown next to the version of each phone ("Bliss 1.4.0").
  final String appName;

  /// The account's photo, when the app has one (else the initial of the name).
  final String? Function()? photoUrl;

  /// The app's notification settings screen (the Notifications row is hidden without it).
  final void Function(BuildContext context)? onNotifications;

  /// After the account asked to be deleted the phone is signed out: the app goes to its sign-in screen here.
  final void Function(BuildContext context)? onSignedOut;

  /// What the deletion takes away and what stays, in the app's words (the Delete account screen lists them).
  final List<String> Function(AppKitLocale locale) deletedItems;
  final List<String> Function(AppKitLocale locale) keptItems;

  /// Chooses a language (null = like the phone): stored on the phone and, when signed in, sent to the server so
  /// push and email follow it.
  Future<void> chooseLanguage(String? language) async {
    await locale.choose(language);
    if (auth.signedIn) await auth.setLocale(locale.current);
  }

  /// After a sign-in: tells the server the language the phone shows, when it does not know it yet.
  Future<void> syncLanguage() async {
    if (!auth.signedIn) return;
    if (auth.user?['locale'] != locale.current) await auth.setLocale(locale.current);
  }

  /// The name of a sign-in method in the current language.
  String methodName(String method) => switch (method) {
        'apple' => 'Apple',
        'google' => 'Google',
        _ => locale.t('email_password'),
      };
}
