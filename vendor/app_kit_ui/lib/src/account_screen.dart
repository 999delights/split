import 'package:flutter/material.dart';

import 'app_auth.dart';
import 'app_message.dart';
import 'confirm_sheet.dart';
import 'delete_account_screen.dart';
import 'kit.dart';
import 'language_screen.dart';
import 'palette.dart';
import 'widgets.dart';

/// The account: who you are, how you sign in (add or remove Apple, Google, email and password; never the last one),
/// the phones signed in (sign the others out), notifications (the app's screen), language, and Delete account.
///
/// Since 0.2.1 the app chooses what else the screen holds: [onLanguage] (the Language row; the package's
/// LanguageScreen by default, null hides the row when the app keeps the language somewhere else), the Notifications
/// row (shown when `AppKit.onNotifications` is given, as before) and [onLogOut] (a red Log out row at the bottom,
/// asked once in the package's sheet, with a small Delete account under it).
class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key, required this.kit, this.onLanguage = AccountScreen.openLanguage, this.onLogOut});
  final AppKit kit;

  /// Opens the language choice from the Language row; null = no Language row.
  final void Function(BuildContext context, AppKit kit)? onLanguage;

  /// Signs this phone out, after the person confirmed in the package's sheet; null = no Log out row (and Delete
  /// account stays the big red button, as in 0.2.0).
  final Future<void> Function()? onLogOut;

  /// The package's own language screen (the Language row's default).
  static void openLanguage(BuildContext context, AppKit kit) =>
      Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => LanguageScreen(kit: kit)));

  /// Opens the screen over the current one.
  static Future<void> open(BuildContext context, AppKit kit) =>
      Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => AccountScreen(kit: kit)));

  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  Map<String, dynamic>? methods, devices;
  bool loading = true, failed = false, busy = false;

  AppKit get kit => widget.kit;
  AppAuth get auth => kit.auth;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    if (mounted) setState(() => loading = true);
    try {
      final answers = await Future.wait([auth.methods(), auth.devices(), auth.me()]);
      if (!mounted) return;
      setState(() {
        methods = answers[0];
        devices = answers[1];
        failed = false;
      });
    } catch (_) {
      if (mounted) setState(() => failed = true);
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  List<String> get linked => [for (final p in methods?['providers'] as List? ?? const []) '$p'];
  bool get hasPassword => methods?['password_enabled'] == true;
  int get count => linked.length + (hasPassword ? 1 : 0);

  Map<String, dynamic> detail(String method) => Map<String, dynamic>.from((methods?['methods'] as List? ?? const [])
      .whereType<Map>()
      .firstWhere((m) => m['method'] == method, orElse: () => const {}));

  /// Does the change after the "Confirm it's you" sheet; the outcome comes up as the app's bottom message.
  Future<void> change(Future<bool> Function(Map<String, dynamic> proof) work, String Function() success,
      {Duration shown = const Duration(seconds: 4)}) async {
    if (busy) return;
    final messenger = AppMessenger.of(context, palette: kit.palette);
    final proof = await confirmItsYou(context, kit, hasPassword: hasPassword, linked: linked);
    if (proof == null || !mounted) return;
    setState(() => busy = true);
    try {
      if (!await work(proof)) return;
      await load();
      messenger.show(success(), duration: shown);
    } on AppAuthFailure catch (e) {
      messenger.show(kit.locale.error(e.code));
    } catch (_) {
      messenger.show(kit.locale.error('generic'));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> add(String method) async {
    final name = kit.methodName(method);
    if (method == 'password') {
      final typed = await askEmail();
      if (typed == null || !mounted) return;
      return change((proof) async {
        await auth.linkEmail(typed.$1, typed.$2, proof);
        return true;
      }, () => kit.locale.t('email_sent'), shown: const Duration(seconds: 8));
    }
    return change((proof) => method == 'apple' ? auth.apple(link: true, proof: proof) : auth.google(link: true, proof: proof),
        () => kit.locale.t('added_msg', {'method': name}));
  }

  Future<void> remove(String method) => change((proof) async {
        await auth.unlink(method, proof);
        return true;
      }, () => kit.locale.t('removed_msg', {'method': kit.methodName(method)}));

  Future<void> signOut(Map device) async {
    final messenger = AppMessenger.of(context, palette: kit.palette);
    setState(() => busy = true);
    try {
      await auth.revokeDevice('${device['id']}');
      await load();
      messenger.show(kit.locale.t('signed_out_msg', {'device': deviceName(device)}));
    } on AppAuthFailure catch (e) {
      messenger.show(kit.locale.error(e.code));
    } catch (_) {
      messenger.show(kit.locale.error('generic'));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  /// The address and the new password for email sign-in (a sheet); null when cancelled.
  Future<(String, String)?> askEmail() => showModalBottomSheet<(String, String)>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kit.palette.card,
      builder: (_) => AppKitTheme(palette: kit.palette, child: _EmailSheet(kit: kit)));

  void openDelete() => Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => DeleteAccountScreen(kit: kit, hasPassword: hasPassword, linked: linked)));

  /// Log out: asked once in a sheet at the bottom (the package's look), then the app signs the phone out.
  Future<void> logOut() async {
    final p = kit.palette;
    final l = kit.locale;
    final sure = await showModalBottomSheet<bool>(
        context: context,
        backgroundColor: p.card,
        builder: (sheet) => AppKitTheme(
            palette: p,
            child: SafeArea(
                child: Padding(
                    padding: const EdgeInsets.fromLTRB(22, 22, 22, 12),
                    child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(l.t('log_out_title'), style: TextStyle(color: p.text, fontSize: 20, fontWeight: FontWeight.w700)),
                      const SizedBox(height: 8),
                      Text(l.t('log_out_text'), style: TextStyle(color: p.grey, fontSize: 14.5, height: 1.4)),
                      const SizedBox(height: 20),
                      KitDangerButton(l.t('log_out'),
                          key: const Key('log-out-confirm'), palette: p, filled: true, onPressed: () => Navigator.pop(sheet, true)),
                      const SizedBox(height: 4),
                      SizedBox(
                          width: double.infinity,
                          child: TextButton(
                              key: const Key('log-out-cancel'),
                              onPressed: () => Navigator.pop(sheet, false),
                              child: Text(l.t('cancel'), style: TextStyle(color: p.grey)))),
                    ])))));
    if (sure != true || !mounted) return;
    await widget.onLogOut!();
  }

  static String deviceName(Map device) {
    final name = '${device['name'] ?? ''}'.trim();
    return name.isNotEmpty ? name : '${device['model'] ?? device['platform'] ?? ''}';
  }

  String methodLine(String method, bool isLinked) {
    final l = kit.locale;
    if (!isLinked) return l.t('not_added');
    final info = detail(method);
    final added = DateTime.tryParse('${info['added_at']}');
    final used = DateTime.tryParse('${info['last_used_at']}');
    return [
      if (added != null) l.t('added', {'date': l.date(added)}),
      l.t('last_used', {'when': used == null ? l.t('never') : l.when(used)}),
    ].join(' · ');
  }

  String deviceLine(Map device) {
    final l = kit.locale;
    final model = '${device['model'] ?? ''}'.trim();
    final version = '${device['app_version'] ?? ''}'.trim();
    final seen = DateTime.tryParse('${device['last_seen_at']}');
    return [
      if (model.isNotEmpty && model != deviceName(device)) model,
      [kit.appName, if (version.isNotEmpty) version].join(' '),
      l.t('last_used', {'when': seen == null ? l.t('never') : l.when(seen)}),
    ].join(' · ');
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
      listenable: Listenable.merge([kit.locale, auth]),
      builder: (context, _) {
        final p = kit.palette, l = kit.locale;
        final user = auth.user ?? const {};
        final name = '${user['display_name'] ?? ''}';
        final email = '${user['email'] ?? ''}';
        final confirmed = (methods?['emails'] as List? ?? const [])
            .whereType<Map>()
            .any((e) => e['email'] == email && e['verified'] == true);
        final rows = ['apple', 'google'].where((m) => auth.providers.contains(m) || linked.contains(m)).toList()
          ..add('password');
        final phones = [
          for (final d in devices?['devices'] as List? ?? const [])
            if (d is Map && (d['signed_in'] == true || d['current'] == true)) d
        ];
        final language = l.choice == null ? l.t('like_phone_short', {'language': l.name(l.current)}) : l.name(l.current);
        return KitScaffold(palette: p, title: l.t('account'), onRefresh: load, children: [
          Padding(
              padding: const EdgeInsets.fromLTRB(4, 8, 4, 6),
              child: Row(children: [
                KitAvatar(palette: p, name: name, photoUrl: kit.photoUrl?.call(), size: 64),
                const SizedBox(width: 16),
                Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(name, style: TextStyle(color: p.text, fontSize: 21, fontWeight: FontWeight.w700)),
                  if (email.isNotEmpty) ...[
                    const SizedBox(height: 3),
                    Text.rich(
                        TextSpan(children: [
                          TextSpan(text: email),
                          if (methods != null)
                            TextSpan(
                                text: ' · ${confirmed ? l.t('confirmed') : l.t('not_confirmed')}',
                                style: TextStyle(color: confirmed ? p.accent : p.amber)),
                        ]),
                        style: TextStyle(color: p.grey, fontSize: 14)),
                  ],
                ])),
              ])),
          if (loading && methods == null) const Padding(padding: EdgeInsets.all(24), child: Center(child: CircularProgressIndicator())),
          if (failed && methods == null)
            Padding(padding: const EdgeInsets.all(16), child: Text(l.t('load_failed'), style: TextStyle(color: p.amber))),
          if (methods != null) ...[
            KitGroup(l.t('sign_in_with'), palette: p),
            KitCard(palette: p, children: [
              for (final method in rows)
                Builder(builder: (context) {
                  final isLinked = method == 'password' ? hasPassword : linked.contains(method);
                  final only = isLinked && count <= 1;
                  final offered = method == 'password' || auth.providers.contains(method);
                  return KitRow(
                      key: Key('method-$method'),
                      palette: p,
                      leading: KitMethodIcon(method, palette: p),
                      title: kit.methodName(method),
                      subtitle: methodLine(method, isLinked),
                      note: only ? l.t('only_way', {'method': kit.methodName(method)}) : null,
                      trailing: isLinked
                          ? KitRowButton(l.t('remove'),
                              key: Key('remove-$method'),
                              color: p.red,
                              palette: p,
                              onPressed: only || busy ? null : () => remove(method))
                          : KitRowButton(l.t('add'),
                              key: Key('add-$method'),
                              color: p.accent,
                              palette: p,
                              onPressed: busy || !offered ? null : () => add(method)));
                }),
            ]),
            Padding(
                padding: const EdgeInsets.fromLTRB(4, 8, 4, 0),
                child: Text(l.t('keep_one'), style: TextStyle(color: p.grey, fontSize: 12.5))),
          ],
          if (devices != null && phones.isNotEmpty) ...[
            KitGroup(l.t('phones'), palette: p),
            KitCard(palette: p, children: [
              for (final device in phones)
                KitRow(
                    key: Key('device-${device['id']}'),
                    palette: p,
                    leading: Icon(Icons.smartphone, color: p.grey),
                    title: deviceName(device),
                    subtitle: deviceLine(device),
                    trailing: device['current'] == true
                        ? KitTag(l.t('this_phone'), palette: p)
                        : KitRowButton(l.t('sign_out'),
                            key: Key('sign-out-${device['id']}'),
                            color: p.red,
                            palette: p,
                            onPressed: busy ? null : () => signOut(device))),
            ]),
          ],
          if (kit.onNotifications != null || widget.onLanguage != null) ...[
            const SizedBox(height: 18),
            KitCard(palette: p, children: [
              if (kit.onNotifications != null)
                KitRow(
                    key: const Key('notifications-row'),
                    palette: p,
                    leading: Icon(Icons.notifications_none, color: p.grey),
                    title: l.t('notifications'),
                    onTap: () => kit.onNotifications!(context)),
              if (widget.onLanguage != null)
                KitRow(
                    key: const Key('language-row'),
                    palette: p,
                    leading: Icon(Icons.translate, color: p.grey),
                    title: l.t('language'),
                    subtitle: language,
                    onTap: () => widget.onLanguage!(context, kit)),
            ]),
          ],
          if (widget.onLogOut != null) ...[
            // Log out, and under it the small Delete account
            const SizedBox(height: 28),
            KitCard(palette: p, children: [
              KitRow(
                  key: const Key('log-out-row'),
                  palette: p,
                  leading: Icon(Icons.logout, color: p.red),
                  title: l.t('log_out'),
                  titleColor: p.red,
                  trailing: const SizedBox(),
                  onTap: busy ? null : logOut),
            ]),
            const SizedBox(height: 14),
            Center(
                child: TextButton(
                    key: const Key('delete-account'),
                    style: TextButton.styleFrom(foregroundColor: p.dim, textStyle: const TextStyle(fontSize: 13)),
                    onPressed: methods == null ? null : openDelete,
                    child: Text(l.t('delete_account')))),
          ] else ...[
            const SizedBox(height: 28),
            KitDangerButton(l.t('delete_account'),
                key: const Key('delete-account'), palette: p, onPressed: methods == null ? null : openDelete),
          ],
        ]);
      });
}

class _EmailSheet extends StatefulWidget {
  const _EmailSheet({required this.kit});
  final AppKit kit;
  @override
  State<_EmailSheet> createState() => _EmailSheetState();
}

class _EmailSheetState extends State<_EmailSheet> {
  final email = TextEditingController(), password = TextEditingController();
  bool hidden = true;
  String? problem;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  void send() {
    final l = widget.kit.locale;
    if (!RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(email.text.trim())) {
      setState(() => problem = l.error('invalid_email'));
    } else if (password.text.length < 12 || password.text.length > 128) {
      setState(() => problem = l.error('password_length_12_128'));
    } else {
      Navigator.of(context).pop((email.text.trim(), password.text));
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.kit.palette, l = widget.kit.locale;
    return Padding(
        padding: EdgeInsets.fromLTRB(20, 0, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
        child: SafeArea(
            top: false,
            child: AutofillGroup(
                child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(l.t('add_email_title'), style: TextStyle(color: p.text, fontSize: 20, fontWeight: FontWeight.w700)),
              const SizedBox(height: 16),
              TextField(
                  key: const Key('add-email'),
                  controller: email,
                  autofocus: true,
                  keyboardType: TextInputType.emailAddress,
                  autocorrect: false,
                  autofillHints: const [AutofillHints.email],
                  style: TextStyle(color: p.text),
                  decoration: InputDecoration(labelText: l.t('email'))),
              const SizedBox(height: 12),
              TextField(
                  key: const Key('add-email-password'),
                  controller: password,
                  obscureText: hidden,
                  enableSuggestions: false,
                  autocorrect: false,
                  autofillHints: const [AutofillHints.newPassword],
                  onSubmitted: (_) => send(),
                  style: TextStyle(color: p.text),
                  decoration: InputDecoration(
                      labelText: l.t('new_password'),
                      suffixIcon: IconButton(
                          tooltip: l.t('show_password'),
                          onPressed: () => setState(() => hidden = !hidden),
                          icon: Icon(hidden ? Icons.visibility : Icons.visibility_off, color: p.grey)))),
              if (problem != null)
                Padding(padding: const EdgeInsets.only(top: 10), child: Text(problem!, style: TextStyle(color: p.red, fontSize: 13))),
              const SizedBox(height: 16),
              FilledButton(key: const Key('add-email-send'), onPressed: send, child: Text(l.t('send_link'))),
              TextButton(
                  onPressed: () => Navigator.of(context).pop(),
                  style: TextButton.styleFrom(foregroundColor: p.grey),
                  child: Text(l.t('cancel'))),
            ]))));
  }
}
