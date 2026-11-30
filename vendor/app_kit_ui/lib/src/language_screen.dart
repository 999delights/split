import 'package:flutter/material.dart';

import 'app_auth.dart';
import 'app_message.dart';
import 'kit.dart';
import 'palette.dart';
import 'widgets.dart';

/// Language: "Like the phone (Now: {language})", then the six languages in their own words. The choice is stored on the
/// phone and sent to the server, so notifications and emails come in it too.
class LanguageScreen extends StatefulWidget {
  const LanguageScreen({super.key, required this.kit});
  final AppKit kit;

  @override
  State<LanguageScreen> createState() => _LanguageScreenState();
}

class _LanguageScreenState extends State<LanguageScreen> {
  bool busy = false;

  Future<void> choose(String? language) async {
    if (busy) return;
    final kit = widget.kit;
    final messenger = AppMessenger.of(context, palette: kit.palette);
    setState(() => busy = true);
    try {
      await kit.chooseLanguage(language);
    } on AppAuthFailure catch (e) {
      messenger.show(kit.locale.error(e.code));
    } catch (_) {
      messenger.show(kit.locale.error('generic'));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final kit = widget.kit;
    return ListenableBuilder(
        listenable: kit.locale,
        builder: (context, _) {
          final p = kit.palette, l = kit.locale;
          return KitScaffold(palette: p, title: l.t('language'), children: [
            const SizedBox(height: 8),
            _Choice(
                key: const Key('language-phone'),
                palette: p,
                label: l.t('like_phone'),
                note: l.t('now', {'language': l.name(l.phone)}),
                chosen: l.choice == null,
                onTap: () => choose(null)),
            const SizedBox(height: 10),
            for (final language in l.supported)
              _Choice(
                  key: Key('language-$language'),
                  palette: p,
                  label: l.name(language),
                  chosen: l.choice == language,
                  onTap: () => choose(language)),
            Padding(
                padding: const EdgeInsets.fromLTRB(4, 12, 4, 0),
                child: Text(l.t('language_note'), style: TextStyle(color: p.grey, fontSize: 13, height: 1.4))),
          ]);
        });
  }
}

class _Choice extends StatelessWidget {
  const _Choice(
      {super.key, required this.palette, required this.label, this.note = '', required this.chosen, required this.onTap});
  final AppKitPalette palette;
  final String label, note;
  final bool chosen;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Material(
          color: chosen ? palette.field : palette.card,
          shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(palette.radius > 14 ? 14 : palette.radius),
              side: palette.line == null ? BorderSide.none : BorderSide(color: palette.line!)),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
              onTap: onTap,
              child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 13, 14, 13),
                  child: Row(children: [
                    Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(label, style: TextStyle(fontSize: 16, color: palette.text, fontWeight: FontWeight.w500)),
                      if (note.isNotEmpty) ...[
                        const SizedBox(height: 2),
                        Text(note, style: TextStyle(color: palette.grey, fontSize: 13)),
                      ],
                    ])),
                    Icon(chosen ? Icons.check_circle : Icons.radio_button_unchecked,
                        size: 22, color: chosen ? palette.accent : palette.dim),
                  ])))));
}
