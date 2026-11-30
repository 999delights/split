import 'package:flutter/material.dart';

import 'palette.dart';

/// A package screen: the app's palette around a scaffold with a plain title bar and a scrolling body.
class KitScaffold extends StatelessWidget {
  const KitScaffold({super.key, required this.palette, required this.title, required this.children, this.onRefresh});
  final AppKitPalette palette;
  final String title;
  final List<Widget> children;
  final Future<void> Function()? onRefresh;

  @override
  Widget build(BuildContext context) {
    final list = ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
        physics: const AlwaysScrollableScrollPhysics(),
        children: children);
    return AppKitTheme(
        palette: palette,
        child: Scaffold(
            appBar: AppBar(title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700))),
            body: SafeArea(
                top: false,
                child: onRefresh == null
                    ? list
                    : RefreshIndicator(
                        color: palette.accent, backgroundColor: palette.card, onRefresh: onRefresh!, child: list))));
  }
}

/// A group title above a card ("Sign in with").
class KitGroup extends StatelessWidget {
  const KitGroup(this.title, {super.key, required this.palette});
  final String title;
  final AppKitPalette palette;

  @override
  Widget build(BuildContext context) => Padding(
      padding: const EdgeInsets.fromLTRB(4, 18, 4, 8),
      child: Text(title, style: TextStyle(color: palette.grey, fontSize: 13, fontWeight: FontWeight.w600)));
}

/// Rows in one card, split by thin lines.
class KitCard extends StatelessWidget {
  const KitCard({super.key, required this.palette, required this.children});
  final AppKitPalette palette;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Container(
      decoration: BoxDecoration(
          color: palette.card,
          borderRadius: palette.corners,
          border: palette.line == null ? null : Border.all(color: palette.line!)),
      clipBehavior: Clip.antiAlias,
      child: Material(
          type: MaterialType.transparency,
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            for (var i = 0; i < children.length; i++) ...[
              if (i > 0) Divider(height: 1, thickness: 1, color: palette.line ?? palette.background),
              children[i],
            ]
          ])));
}

/// One line in a card: something on the left, a title, a short line under it (and maybe a note), and what it leads to.
class KitRow extends StatelessWidget {
  const KitRow({
    super.key,
    required this.palette,
    required this.title,
    this.leading,
    this.subtitle = '',
    this.note,
    this.trailing,
    this.onTap,
    this.titleColor,
  });
  final AppKitPalette palette;
  final Widget? leading;
  final String title, subtitle;
  final String? note;
  final Widget? trailing;
  final VoidCallback? onTap;
  final Color? titleColor;

  @override
  Widget build(BuildContext context) => InkWell(
      onTap: onTap,
      child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 13, 10, 13),
          child: Row(children: [
            if (leading != null) ...[leading!, const SizedBox(width: 14)],
            Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(title,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: titleColor ?? palette.text)),
              if (subtitle.isNotEmpty) ...[
                const SizedBox(height: 2),
                Text(subtitle, style: TextStyle(color: palette.grey, fontSize: 13, height: 1.3)),
              ],
              if (note != null) ...[
                const SizedBox(height: 6),
                Text(note!, style: TextStyle(color: palette.amber, fontSize: 12.5, height: 1.35)),
              ],
            ])),
            if (trailing != null) ...[const SizedBox(width: 8), trailing!]
            else if (onTap != null)
              Icon(Icons.chevron_right, color: palette.grey),
          ])));
}

/// A small text button inside a row: Add (accent) or Remove / Sign out (red). Without [onPressed] it is dimmed.
class KitRowButton extends StatelessWidget {
  const KitRowButton(this.label, {super.key, required this.color, required this.palette, this.onPressed});
  final String label;
  final Color color;
  final AppKitPalette palette;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) => TextButton(
      onPressed: onPressed,
      style: TextButton.styleFrom(
          foregroundColor: color,
          disabledForegroundColor: palette.dim,
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
          padding: const EdgeInsets.symmetric(horizontal: 12)),
      child: Text(label));
}

/// A small tag next to a title ("this phone").
class KitTag extends StatelessWidget {
  const KitTag(this.label, {super.key, required this.palette});
  final String label;
  final AppKitPalette palette;

  @override
  Widget build(BuildContext context) => Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(color: palette.field, borderRadius: BorderRadius.circular(20)),
      child: Text(label, style: TextStyle(color: palette.accent, fontSize: 12, fontWeight: FontWeight.w600)));
}

/// A big red button at the bottom of a screen.
class KitDangerButton extends StatelessWidget {
  const KitDangerButton(this.label, {super.key, required this.palette, this.onPressed, this.filled = false});
  final String label;
  final AppKitPalette palette;
  final VoidCallback? onPressed;
  final bool filled;

  @override
  Widget build(BuildContext context) => SizedBox(
      width: double.infinity,
      child: filled
          ? FilledButton(
              onPressed: onPressed,
              style: FilledButton.styleFrom(backgroundColor: palette.red, foregroundColor: palette.background),
              child: Text(label, style: const TextStyle(fontWeight: FontWeight.w700)))
          : OutlinedButton(
              onPressed: onPressed,
              style: OutlinedButton.styleFrom(foregroundColor: palette.red, side: BorderSide(color: palette.red)),
              child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))));
}

/// The round picture of the account: its photo, else the initial of its name.
class KitAvatar extends StatelessWidget {
  const KitAvatar({super.key, required this.palette, required this.name, this.photoUrl, this.size = 64, this.ring = false});
  final AppKitPalette palette;
  final String name;
  final String? photoUrl;
  final double size;
  final bool ring;

  static String initial(String name) {
    final trimmed = name.trim();
    return trimmed.isEmpty ? '?' : String.fromCharCodes(trimmed.runes.take(1)).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    final inner = ring ? size - 6 : size;
    final letter = Text(initial(name),
        style: TextStyle(color: palette.text, fontSize: inner * 0.42, fontWeight: FontWeight.w700, height: 1));
    Widget circle = Container(
        width: inner,
        height: inner,
        alignment: Alignment.center,
        decoration: BoxDecoration(color: palette.field, shape: BoxShape.circle),
        clipBehavior: Clip.antiAlias,
        child: photoUrl == null || photoUrl!.isEmpty
            ? letter
            : Image.network(photoUrl!, width: inner, height: inner, fit: BoxFit.cover, errorBuilder: (context, error, stack) => letter));
    if (!ring) return circle;
    return Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: palette.accent, width: 2)),
        child: circle);
  }
}

/// The mark of a sign-in method.
class KitMethodIcon extends StatelessWidget {
  const KitMethodIcon(this.method, {super.key, required this.palette});
  final String method;
  final AppKitPalette palette;

  @override
  Widget build(BuildContext context) {
    final Widget mark = switch (method) {
      'apple' => Icon(Icons.apple, color: palette.text, size: 22),
      'google' => Text('G', style: TextStyle(color: palette.text, fontSize: 18, fontWeight: FontWeight.w800)),
      _ => Icon(Icons.mail_outline, color: palette.text, size: 20),
    };
    return Container(
        width: 36,
        height: 36,
        alignment: Alignment.center,
        decoration: BoxDecoration(color: palette.field, borderRadius: BorderRadius.circular(10)),
        child: mark);
  }
}
