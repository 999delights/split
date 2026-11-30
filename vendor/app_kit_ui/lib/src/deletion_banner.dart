import 'package:flutter/material.dart';

import 'app_auth.dart';
import 'app_message.dart';
import 'kit.dart';

/// For the app's home: while a deletion is pending, "Your account will be deleted on {date}", "Changed your mind?
/// Nothing is lost yet." and Cancel deletion. Nothing at all otherwise. It follows [AppAuth] (a sign-in during the
/// grace period, /me, a cancel).
class DeletionBanner extends StatefulWidget {
  const DeletionBanner({super.key, required this.kit, this.margin = const EdgeInsets.fromLTRB(16, 8, 16, 8)});
  final AppKit kit;
  final EdgeInsets margin;

  @override
  State<DeletionBanner> createState() => _DeletionBannerState();
}

class _DeletionBannerState extends State<DeletionBanner> {
  bool busy = false;

  Future<void> cancel() async {
    final kit = widget.kit;
    final messenger = AppMessenger.of(context, palette: kit.palette);
    setState(() => busy = true);
    try {
      await kit.auth.cancelDeletion();
      messenger.show(kit.locale.t('deletion_cancelled'));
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
        listenable: Listenable.merge([kit.auth, kit.locale]),
        builder: (context, _) {
          final date = kit.auth.deletionDate;
          if (date == null) return const SizedBox.shrink();
          final p = kit.palette, l = kit.locale;
          return Container(
              key: const Key('deletion-banner'),
              margin: widget.margin,
              padding: const EdgeInsets.fromLTRB(16, 14, 8, 10),
              decoration: BoxDecoration(
                  color: p.card, borderRadius: p.corners, border: Border.all(color: p.amber.withValues(alpha: 0.6))),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(Icons.schedule, color: p.amber, size: 20),
                  const SizedBox(width: 10),
                  Expanded(
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(l.t('deleted_on', {'date': l.date(date)}),
                        style: TextStyle(color: p.text, fontSize: 15, fontWeight: FontWeight.w700, height: 1.3)),
                    const SizedBox(height: 4),
                    Text(l.t('changed_mind'), style: TextStyle(color: p.grey, fontSize: 13.5, height: 1.35)),
                  ])),
                ]),
                Align(
                    alignment: Alignment.centerRight,
                    child: TextButton(
                        key: const Key('cancel-deletion'),
                        onPressed: busy ? null : cancel,
                        style: TextButton.styleFrom(
                            foregroundColor: p.accent, textStyle: const TextStyle(fontWeight: FontWeight.w700)),
                        child: Text(l.t('cancel_deletion')))),
              ]));
        });
  }
}
