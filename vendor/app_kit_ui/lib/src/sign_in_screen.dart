import 'package:flutter/material.dart';

import 'app_auth.dart';
import 'kit.dart';
import 'palette.dart';

/// Sign in or create an account: Apple and Google (when the app offers them) and email with password, plus
/// "forgot password" and "resend confirmation". [onSignedIn] runs once there is a session.
class SignInScreen extends StatefulWidget {
  const SignInScreen(
      {super.key, required this.kit, required this.title, required this.onSignedIn, this.initialCreating = false});
  final AppKit kit;
  final String title;
  final VoidCallback onSignedIn;
  final bool initialCreating;

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final email = TextEditingController(), password = TextEditingController(), name = TextEditingController();
  late bool creating = widget.initialCreating;
  bool busy = false;
  String? notice;

  AppKit get kit => widget.kit;

  Future<void> run(Future<void> Function() action, {bool signedIn = false}) async {
    if (busy) return;
    setState(() {
      busy = true;
      notice = null;
    });
    try {
      await action();
      if (mounted && signedIn && kit.auth.signedIn) {
        await kit.syncLanguage();
        widget.onSignedIn();
      }
    } on AppAuthFailure catch (e) {
      if (mounted) setState(() => notice = kit.locale.error(e.code));
    } catch (_) {
      if (mounted) setState(() => notice = kit.locale.error('generic'));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
      listenable: kit.locale,
      builder: (context, _) {
        final p = kit.palette, l = kit.locale, auth = kit.auth;
        return AppKitTheme(
            palette: p,
            child: Scaffold(
                appBar: AppBar(title: Text(widget.title)),
                body: SafeArea(
                    child: Center(
                        child: SingleChildScrollView(
                            padding: const EdgeInsets.all(24),
                            child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 440),
                                child: AutofillGroup(
                                    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                                  Text(creating ? l.t('create_your_account') : l.t('welcome_back'),
                                      style: TextStyle(color: p.text, fontSize: 24, fontWeight: FontWeight.w700)),
                                  const SizedBox(height: 24),
                                  for (final provider in auth.providers) ...[
                                    OutlinedButton.icon(
                                        key: Key('sign-in-$provider'),
                                        onPressed: busy
                                            ? null
                                            : () => run(provider == 'apple' ? auth.apple : auth.google, signedIn: true),
                                        icon: Icon(provider == 'apple' ? Icons.apple : Icons.account_circle_outlined),
                                        label: Text(l.t('continue_with', {'method': kit.methodName(provider)}))),
                                    const SizedBox(height: 10),
                                  ],
                                  if (auth.providers.isNotEmpty)
                                    Padding(
                                        padding: const EdgeInsets.symmetric(vertical: 10),
                                        child: Text(l.t('or_email'),
                                            textAlign: TextAlign.center, style: TextStyle(color: p.grey))),
                                  if (creating) ...[
                                    TextField(
                                        controller: name,
                                        autofillHints: const [AutofillHints.name],
                                        style: TextStyle(color: p.text),
                                        decoration: InputDecoration(labelText: l.t('name'))),
                                    const SizedBox(height: 12),
                                  ],
                                  TextField(
                                      key: const Key('sign-in-email'),
                                      controller: email,
                                      keyboardType: TextInputType.emailAddress,
                                      autocorrect: false,
                                      autofillHints: const [AutofillHints.email],
                                      style: TextStyle(color: p.text),
                                      decoration: InputDecoration(labelText: l.t('email'))),
                                  const SizedBox(height: 12),
                                  TextField(
                                      key: const Key('sign-in-password'),
                                      controller: password,
                                      obscureText: true,
                                      enableSuggestions: false,
                                      autocorrect: false,
                                      autofillHints: [creating ? AutofillHints.newPassword : AutofillHints.password],
                                      style: TextStyle(color: p.text),
                                      decoration: InputDecoration(labelText: l.t('password'))),
                                  const SizedBox(height: 16),
                                  if (notice != null)
                                    Padding(
                                        padding: const EdgeInsets.only(bottom: 12),
                                        child: Text(notice!, style: TextStyle(color: p.amber))),
                                  FilledButton(
                                      key: const Key('sign-in-submit'),
                                      onPressed: busy
                                          ? null
                                          : () => run(() async {
                                                if (creating) {
                                                  await auth.register(email.text, password.text, name.text);
                                                  if (mounted) setState(() => notice = l.t('check_email'));
                                                } else {
                                                  await auth.login(email.text, password.text);
                                                }
                                              }, signedIn: !creating),
                                      child: Text(creating ? l.t('create_account') : l.t('sign_in'))),
                                  TextButton(
                                      onPressed: busy
                                          ? null
                                          : () => setState(() {
                                                creating = !creating;
                                                notice = null;
                                              }),
                                      child: Text(creating ? l.t('have_account') : l.t('new_account'))),
                                  TextButton(
                                      onPressed: busy
                                          ? null
                                          : () => run(() async {
                                                await auth.forgotPassword(email.text);
                                                if (mounted) setState(() => notice = l.t('check_email'));
                                              }),
                                      child: Text(l.t('forgot_password'))),
                                  TextButton(
                                      onPressed: busy
                                          ? null
                                          : () => run(() async {
                                                await auth.resendVerification(email.text);
                                                if (mounted) setState(() => notice = l.t('check_email'));
                                              }),
                                      child: Text(l.t('resend'))),
                                ]))))))));
      });
}
