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
    required this.palette,
    required this.appName,
    this.photoUrl,
    this.onNotifications,
    this.onSignedOut,
    List<String> Function(AppKitLocale locale)? deletedItems,
    List<String> Function(AppKitLocale locale)? keptItems,
  })  : deletedItems = deletedItems ?? ((_) => const []),
        keptItems = keptItems ?? ((_) => const []);

  final AppAuth auth;
  final AppKitLocale locale;
  final AppKitPalette palette;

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
