import 'package:flutter/material.dart';

/// The app's own colours. Every screen of the package is drawn with these, so each app keeps its look: the app
/// passes its palette once (in [AppKit]) and nothing in the package has an app's colour of its own.
@immutable
class AppKitPalette {
  const AppKitPalette({
    required this.background,
    required this.card,
    required this.field,
    required this.text,
    required this.grey,
    required this.dim,
    required this.accent,
    required this.onAccent,
    required this.red,
    required this.amber,
    this.line,
    this.radius = 20,
    this.brightness = Brightness.dark,
  });

  /// The screen behind everything.
  final Color background;

  /// Groups and rows.
  final Color card;

  /// Text fields, the bottom message, a chosen choice.
  final Color field;

  /// Titles and body text.
  final Color text;

  /// Second lines and group titles.
  final Color grey;

  /// What cannot be used right now (a dimmed button, an unticked choice).
  final Color dim;

  /// The app's one colour: Add, the ring of the avatar, ticks, the main button.
  final Color accent;

  /// Text on the accent colour.
  final Color onAccent;

  /// Remove, Sign out, Delete.
  final Color red;

  /// Warnings (the deletion banner).
  final Color amber;

  /// A thin border around cards, for apps whose cards have one (null: none).
  final Color? line;

  /// Corner radius of cards.
  final double radius;

  /// Light or dark: the system bars, the keyboard and Material's own defaults follow it (0.2.2; dark before).
  final Brightness brightness;

  BorderRadius get corners => BorderRadius.circular(radius);

  /// The Material theme the package's screens and sheets use, built from these colours only.
  ThemeData theme() {
    final scheme = (brightness == Brightness.light ? ColorScheme.light : ColorScheme.dark)(
      primary: accent,
      onPrimary: onAccent,
      secondary: accent,
      onSecondary: onAccent,
      surface: card,
      onSurface: text,
      onSurfaceVariant: grey,
      error: red,
      outline: line ?? dim,
    );
    return ThemeData(
      brightness: brightness,
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: background,
      canvasColor: background,
      appBarTheme: AppBarTheme(
          backgroundColor: background,
          foregroundColor: text,
          surfaceTintColor: Colors.transparent,
          elevation: 0,
          centerTitle: false),
      bottomSheetTheme: BottomSheetThemeData(
          backgroundColor: card,
          surfaceTintColor: Colors.transparent,
          showDragHandle: true,
          dragHandleColor: dim,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(radius + 4)))),
      textButtonTheme: TextButtonThemeData(style: TextButton.styleFrom(foregroundColor: accent)),
      filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
              backgroundColor: accent,
              foregroundColor: onAccent,
              padding: const EdgeInsets.symmetric(vertical: 14),
              shape: const StadiumBorder())),
      outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
              foregroundColor: text,
              side: BorderSide(color: line ?? dim),
              padding: const EdgeInsets.symmetric(vertical: 12),
              shape: const StadiumBorder())),
      inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: field,
          labelStyle: TextStyle(color: grey),
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none)),
      progressIndicatorTheme: ProgressIndicatorThemeData(color: accent),
      dividerTheme: DividerThemeData(color: line ?? field, thickness: 1),
      textSelectionTheme: TextSelectionThemeData(cursorColor: accent),
    );
  }
}

/// Puts the palette (and its theme) around a package screen or sheet.
class AppKitTheme extends InheritedWidget {
  AppKitTheme({super.key, required this.palette, required Widget child})
      : super(child: Theme(data: palette.theme(), child: child));

  final AppKitPalette palette;

  static AppKitPalette? maybeOf(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AppKitTheme>()?.palette;

  @override
  bool updateShouldNotify(AppKitTheme oldWidget) => oldWidget.palette != palette;
}
