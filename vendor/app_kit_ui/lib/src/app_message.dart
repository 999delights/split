import 'dart:async';

import 'package:flutter/material.dart';

import 'palette.dart';

/// The app's own message at the bottom of the screen (in place of the Material pill): it comes up from under the
/// screen's edge with a small spring (easeOutBack), stays a few seconds, and goes back down. It can be swiped down,
/// and it can carry one action ("View"). One at a time: a new message sends the one before away.
class AppMessenger {
  AppMessenger._(this._overlay, this._palette);
  final OverlayState _overlay;
  final AppKitPalette? _palette;

  /// Taken before an await, like ScaffoldMessenger.of: the message can still be shown after the screen moved on.
  /// The colours are the nearest [AppKitTheme]'s, or [palette].
  static AppMessenger of(BuildContext context, {AppKitPalette? palette}) =>
      AppMessenger._(Overlay.of(context, rootOverlay: true), palette ?? AppKitTheme.maybeOf(context));

  static _MessageState? _current;

  void show(String text, {Duration duration = const Duration(seconds: 4), String? action, VoidCallback? onAction}) {
    _current?.leave();
    late final OverlayEntry entry;
    entry = OverlayEntry(
        builder: (_) => _Message(
            text: text,
            duration: duration,
            action: action,
            onAction: onAction,
            palette: _palette,
            onGone: () {
              if (entry.mounted) entry.remove();
            }));
    _overlay.insert(entry);
  }
}

/// Shows one message at the bottom of the screen (AppMessenger.of(context).show).
void showAppMessage(BuildContext context, String text,
        {Duration duration = const Duration(seconds: 4), String? action, VoidCallback? onAction, AppKitPalette? palette}) =>
    AppMessenger.of(context, palette: palette).show(text, duration: duration, action: action, onAction: onAction);

class _Message extends StatefulWidget {
  const _Message(
      {required this.text, required this.duration, required this.onGone, this.action, this.onAction, this.palette});
  final String text;
  final Duration duration;
  final String? action;
  final VoidCallback? onAction;
  final VoidCallback onGone;
  final AppKitPalette? palette;
  @override
  State<_Message> createState() => _MessageState();
}

class _MessageState extends State<_Message> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 420), reverseDuration: const Duration(milliseconds: 260));
  // from under the bottom edge, a little past its place and back: it "comes in"
  late final Animation<Offset> _slide = Tween(begin: const Offset(0, 1.8), end: Offset.zero)
      .animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutBack, reverseCurve: Curves.easeInCubic));
  Timer? _hold;
  double _drag = 0;
  bool _leaving = false;

  @override
  void initState() {
    super.initState();
    AppMessenger._current = this;
    _controller.forward();
    _hold = Timer(widget.duration, leave);
  }

  void leave() {
    if (_leaving || !mounted) return;
    _leaving = true;
    _hold?.cancel();
    if (AppMessenger._current == this) AppMessenger._current = null;
    _controller.reverse().whenComplete(widget.onGone);
  }

  @override
  void dispose() {
    _hold?.cancel();
    if (AppMessenger._current == this) AppMessenger._current = null;
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final bottom = MediaQuery.of(context).padding.bottom;
    final scheme = Theme.of(context).colorScheme;
    final p = widget.palette;
    return Positioned(
        left: 16,
        right: 16,
        bottom: bottom + 14,
        child: SlideTransition(
            position: _slide,
            child: Transform.translate(
                offset: Offset(0, _drag),
                child: GestureDetector(
                    onVerticalDragUpdate: (d) => setState(() => _drag = (_drag + d.delta.dy).clamp(0, 200)),
                    onVerticalDragEnd: (d) {
                      if (_drag > 40 || (d.primaryVelocity ?? 0) > 300) {
                        leave();
                      } else {
                        setState(() => _drag = 0);
                      }
                    },
                    child: Material(
                        key: const Key('app-message'),
                        color: p?.field ?? scheme.inverseSurface,
                        elevation: 6,
                        shadowColor: Colors.black,
                        borderRadius: BorderRadius.circular(18),
                        child: Padding(
                            padding: const EdgeInsets.fromLTRB(18, 14, 10, 14),
                            child: Row(children: [
                              Expanded(
                                  child: Text(widget.text,
                                      style: TextStyle(
                                          color: p?.text ?? scheme.onInverseSurface, fontSize: 14, height: 1.35))),
                              if (widget.action != null)
                                TextButton(
                                    onPressed: () {
                                      leave();
                                      widget.onAction?.call();
                                    },
                                    style: TextButton.styleFrom(foregroundColor: p?.accent ?? scheme.inversePrimary),
                                    child: Text(widget.action!)),
                              const SizedBox(width: 6),
                            ])))))));
  }
}
