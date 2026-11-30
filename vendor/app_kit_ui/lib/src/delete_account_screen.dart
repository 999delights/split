import 'package:flutter/material.dart';

import 'app_auth.dart';
import 'app_message.dart';
import 'confirm_sheet.dart';
import 'kit.dart';
import 'widgets.dart';

/// Delete account: what happens (deleted 7 days after confirming, cancel by signing in), what is deleted and what
/// stays (the app's lists), and the red button. The request ends every session, so the phone is signed out; the
/// app's [AppKit.onSignedOut] takes over, and the [DeletionBanner] shows the date after the next sign-in.
class DeleteAccountScreen extends StatefulWidget {
  const DeleteAccountScreen({super.key, required this.kit, this.hasPassword, this.linked});
  final AppKit kit;

  /// How the account can confirm it is its owner (read from the server when not given).
  final bool? hasPassword;
  final List<String>? linked;

  @override
  State<DeleteAccountScreen> createState() => _DeleteAccountScreenState();
}

class _DeleteAccountScreenState extends State<DeleteAccountScreen> {
  bool busy = false;
  bool? hasPassword;
  List<String>? linked;

  AppKit get kit => widget.kit;

  @override
  void initState() {
    super.initState();
    hasPassword = widget.hasPassword;
    linked = widget.linked;
    if (hasPassword == null || linked == null) _methods();
  }

  Future<void> _methods() async {
    try {
      final m = await kit.auth.methods();
      if (!mounted) return;
      setState(() {
        hasPassword = m['password_enabled'] == true;
        linked = [for (final p in m['providers'] as List? ?? const []) '$p'];
      });
    } catch (_) {
      // the button stays dimmed; pulling the account screen again reloads
    }
  }

  Future<void> delete() async {
    if (busy || hasPassword == null || linked == null) return;
    final messenger = AppMessenger.of(context, palette: kit.palette);
    final navigator = Navigator.of(context);
    final proof = await confirmItsYou(context, kit, hasPassword: hasPassword!, linked: linked!);
    if (proof == null || !mounted) return;
    setState(() => busy = true);
    try {
      await kit.auth.requestDeletion(proof);
      final date = kit.auth.deletionDate;
      if (date != null) messenger.show('${kit.locale.t('deleted_on', {'date': kit.locale.date(date)})}.');
      if (!mounted) return;
      if (kit.onSignedOut != null) {
        kit.onSignedOut!(context);
      } else {
        navigator.popUntil((route) => route.isFirst);
      }
    } on AppAuthFailure catch (e) {
      messenger.show(kit.locale.error(e.code));
    } catch (_) {
      messenger.show(kit.locale.error('generic'));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
      listenable: kit.locale,
      builder: (context, _) {
        final p = kit.palette, l = kit.locale;
        Widget list(String title, List<String> items, IconData icon, Color color) => Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  KitGroup(title, palette: p),
                  KitCard(palette: p, children: [
                    for (final item in items)
                      Padding(
                          padding: const EdgeInsets.fromLTRB(16, 12, 16, 12),
                          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Icon(icon, size: 18, color: color),
                            const SizedBox(width: 12),
                            Expanded(child: Text(item, style: TextStyle(color: p.text, fontSize: 15, height: 1.35))),
                          ])),
                  ]),
                ]);
        final deleted = kit.deletedItems(l), kept = kit.keptItems(l);
        return KitScaffold(palette: p, title: l.t('delete_account'), children: [
          Padding(
              padding: const EdgeInsets.fromLTRB(4, 8, 4, 4),
              child: Text(l.t('delete_intro'), style: TextStyle(color: p.text, fontSize: 16, height: 1.45))),
          if (deleted.isNotEmpty) list(l.t('what_deleted'), deleted, Icons.remove_circle_outline, p.red),
          if (kept.isNotEmpty) list(l.t('what_stays'), kept, Icons.check_circle_outline, p.accent),
          const SizedBox(height: 30),
          KitDangerButton(l.t('delete_my_account'),
              key: const Key('delete-my-account'),
              palette: p,
              filled: true,
              onPressed: busy || hasPassword == null ? null : delete),
        ]);
      });
}
