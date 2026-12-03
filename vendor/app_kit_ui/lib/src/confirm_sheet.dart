import 'package:flutter/material.dart';

import 'app_auth.dart';
import 'kit.dart';
import 'palette.dart';

/// "Confirm it's you" before a sign-in method is added or removed and before a deletion: a bottom sheet over the
/// current screen. With a password on the account it asks for it; otherwise it offers Google/Apple already on the
/// account. Answers the re-authentication proof for the server, or null when the person cancelled.
Future<Map<String, dynamic>?> confirmItsYou(BuildContext context, AppKit kit,
    {required bool hasPassword, required List<String> linked}) {
  final providers = [for (final p in kit.auth.providers) if (linked.contains(p)) p];
  return showModalBottomSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kit.palette.card,
      builder: (_) => AppKitTheme(
          palette: kit.palette, child: ConfirmSheet(kit: kit, hasPassword: hasPassword, providers: providers)));
}

class ConfirmSheet extends StatefulWidget {
  const ConfirmSheet({super.key, required this.kit, required this.hasPassword, required this.providers});
  final AppKit kit;
  final bool hasPassword;

  /// Google/Apple on this account that this app offers.
  final List<String> providers;

  @override
  State<ConfirmSheet> createState() => _ConfirmSheetState();
}

class _ConfirmSheetState extends State<ConfirmSheet> {
  final password = TextEditingController();
  bool hidden = true, busy = false;
  String? problem;

  @override
  void dispose() {
    password.dispose();
    super.dispose();
  }

  void confirmPassword() {
    if (password.text.isEmpty) return;
    Navigator.of(context).pop(AppAuth.passwordProof(password.text));
  }

  Future<void> provider(String name) async {
    setState(() {
      busy = true;
      problem = null;
    });
    try {
      final auth = widget.kit.auth;
      final proof = name == 'apple' ? await auth.appleProof() : await auth.googleProof();
      if (!mounted) return;
      if (proof != null) {
        Navigator.of(context).pop(proof);
        return;
      }
    } on AppAuthFailure catch (e) {
      if (mounted) setState(() => problem = widget.kit.locale.error(e.code));
    } catch (_) {
      if (mounted) setState(() => problem = widget.kit.locale.error('generic'));
    }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final kit = widget.kit, p = kit.palette, l = kit.locale;
    final names = widget.providers.isEmpty ? null : widget.providers.map(kit.methodName).join(' / ');
    return Padding(
        padding: EdgeInsets.fromLTRB(20, 0, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
        child: SafeArea(
            top: false,
            child: Column(
                key: const Key('confirm-sheet'),
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(l.t('confirm_title'),
                      style: TextStyle(color: p.text, fontSize: 20, fontWeight: FontWeight.w700)),
                  const SizedBox(height: 8),
                  Text(
                      widget.hasPassword
                          ? l.t('confirm_password_text')
                          : names == null
                              ? l.error('reauthentication_required')
                              : l.t('confirm_provider_text', {'method': names}),
                      style: TextStyle(color: p.grey, fontSize: 15, height: 1.4)),
                  const SizedBox(height: 18),
                  if (widget.hasPassword) ...[
                    TextField(
                        key: const Key('confirm-password'),
                        controller: password,
                        autofocus: true,
                        obscureText: hidden,
                        enableSuggestions: false,
                        autocorrect: false,
                        autofillHints: const [AutofillHints.password],
                        onSubmitted: (_) => confirmPassword(),
                        style: TextStyle(color: p.text),
                        decoration: InputDecoration(
                            labelText: l.t('password'),
                            suffixIcon: IconButton(
                                tooltip: l.t('show_password'),
                                onPressed: () => setState(() => hidden = !hidden),
                                icon: Icon(hidden ? Icons.visibility : Icons.visibility_off, color: p.grey)))),
                    const SizedBox(height: 16),
                    FilledButton(
                        key: const Key('confirm-button'), onPressed: confirmPassword, child: Text(l.t('confirm'))),
                  ] else
                    for (final name in widget.providers) ...[
                      FilledButton.icon(
                          key: Key('continue-$name'),
                          onPressed: busy ? null : () => provider(name),
                          icon: Icon(name == 'apple' ? Icons.apple : Icons.account_circle_outlined, size: 20),
                          label: Text(l.t('continue_with', {'method': kit.methodName(name)}))),
                      const SizedBox(height: 10),
                    ],
                  if (problem != null)
                    Padding(
                        padding: const EdgeInsets.only(top: 10),
                        child: Text(problem!, style: TextStyle(color: p.red, fontSize: 13))),
                  const SizedBox(height: 6),
                  TextButton(
                      key: const Key('confirm-cancel'),
                      onPressed: busy ? null : () => Navigator.of(context).pop(),
                      style: TextButton.styleFrom(foregroundColor: p.grey),
                      child: Text(l.t('cancel'))),
                ])));
  }
}
