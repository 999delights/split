import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'app_config.dart';

/// A thin strip under the status bar on every screen of a DEV or STG build, so nobody mistakes it for the real
/// app: "DEV · split-api.dddcreate.com" in amber, "STG · staging-split-api.dddcreate.com" in sky. It sits in
/// MaterialApp.builder (main.dart), above every route, sheet and dialog, and the app is laid out below it: the
/// screens see a status bar that ends where the strip ends. The status bar above it takes the app's own background
/// (white with a dark clock in the light theme, black with a white clock in the dark one). Production (and a build without APP_ENV) shows nothing.
class EnvironmentBanner extends StatelessWidget {
  const EnvironmentBanner(
      {super.key, required this.child, this.environment = splitEnvironment, this.apiBaseUrl = apiBase});
  final Widget child;
  final String environment, apiBaseUrl;

  static const height = 14.0;
  static const amber = Color(0xFFE6C27A), sky = Color(0xFF8AB4F8);

  /// The word and the colour of an environment; null for production.
  static (String, Color)? marker(String environment) => switch (environment) {
        'development' => ('DEV', amber),
        'staging' => ('STG', sky),
        _ => null,
      };

  @override
  Widget build(BuildContext context) {
    final mark = marker(environment);
    if (mark == null) return child;
    final media = MediaQuery.of(context);
    final top = media.padding.top;
    final host = Uri.tryParse(apiBaseUrl)?.host ?? apiBaseUrl;
    final label = host.isEmpty ? mark.$1 : '${mark.$1} · $host';
    final theme = Theme.of(context);
    final dark = theme.brightness == Brightness.dark;
    return Column(children: [
      AnnotatedRegion<SystemUiOverlayStyle>(
          value: dark ? SystemUiOverlayStyle.light : SystemUiOverlayStyle.dark,
          child: Material(
              key: const Key('environment-banner'),
              color: theme.scaffoldBackgroundColor,
              child: Padding(
                  padding: EdgeInsets.only(top: top),
                  child: Container(
                      key: const Key('environment-strip'),
                      height: height,
                      color: mark.$2,
                      padding: const EdgeInsets.symmetric(horizontal: 12),
                      alignment: Alignment.center,
                      child: Text(label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                              color: Color(0xFF151518),
                              fontSize: 9.5,
                              fontWeight: FontWeight.w800,
                              letterSpacing: 0.4,
                              height: 1)))))),
      Expanded(
          child: MediaQuery(
              data: media.copyWith(
                  padding: media.padding.copyWith(top: 0), viewPadding: media.viewPadding.copyWith(top: 0)),
              child: child)),
    ]);
  }
}
