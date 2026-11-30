import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:flutter/material.dart';

import 'account.dart';
import 'strings.dart';

/// The drawer of Home: the avatar at the top left opens it (a swipe from the left edge too). Who is signed in, then
/// Account (sign-in methods, phones), Groups (Home itself) and Settings, the language switched in place; pinned at the
/// bottom Log out and, small and dim, Delete account. It ends before the split paper name of the top bar, which stays
/// visible over it.
class SplitDrawer extends StatefulWidget {
  const SplitDrawer(
      {super.key, this.kit, this.nickname = '', required this.onSettings, this.width, this.languageOpen = false});

  /// The account (app_kit); none in a build without Split accounts (the rows of the account are then left out).
  final AppKit? kit;

  /// Split's nickname, when the account has no name.
  final String nickname;

  /// Opens Settings over Home (Home reads the nickname again afterwards).
  final VoidCallback onSettings;

  /// How wide: up to the name of the top bar (Home measures it); 85% of the screen otherwise.
  final double? width;

  /// The language buttons open from the start (the screenshots).
  final bool languageOpen;

  @override
  State<SplitDrawer> createState() => _SplitDrawerState();
}

class _SplitDrawerState extends State<SplitDrawer> {
  Map<String, dynamic>? _methods;
  late bool _languages = widget.languageOpen;
  final _buttons = GlobalKey();

  AppKit? get kit => widget.kit;

  @override
  void initState() {
    super.initState();
    if (widget.languageOpen) _showButtons();
    _load();
  }

  /// Whether the email is confirmed, and how the person signs in (the Delete account screen asks it then).
  Future<void> _load() async {
    final kit = this.kit;
    if (kit == null) return;
    try {
      final methods = await kit.auth.methods();
      if (mounted) setState(() => _methods = methods);
    } catch (_) {
      // offline: the header shows the email without saying whether it is confirmed
    }
  }

  String get _name {
    final name = '${kit?.auth.user?['display_name'] ?? ''}'.trim();
    return name.isEmpty ? widget.nickname : name;
  }

  String get _email => '${kit?.auth.user?['email'] ?? ''}';
  bool get _confirmed => (_methods?['emails'] as List? ?? const [])
      .whereType<Map>()
      .any((e) => e['email'] == _email && e['verified'] == true);
  List<String>? get _linked =>
      _methods == null ? null : [for (final p in _methods!['providers'] as List? ?? const []) '$p'];
  bool? get _hasPassword => _methods == null ? null : _methods!['password_enabled'] == true;

  /// The drawer closes and the screen opens over Home; back returns to Home.
  void _open(WidgetBuilder page) {
    final navigator = Navigator.of(context);
    Scaffold.maybeOf(context)?.closeDrawer();
    navigator.push(MaterialPageRoute<void>(builder: page));
  }

  void _close() => Scaffold.maybeOf(context)?.closeDrawer();

  void _toggleLanguages() {
    setState(() => _languages = !_languages);
    if (_languages) _showButtons();
  }

  /// Opened, the buttons are scrolled into sight once they have grown (a small phone).
  void _showButtons() => Future<void>.delayed(const Duration(milliseconds: 260), () {
        final buttons = _buttons.currentContext;
        if (mounted && buttons != null && buttons.mounted) {
          Scrollable.ensureVisible(buttons,
              duration: const Duration(milliseconds: 200),
              alignmentPolicy: ScrollPositionAlignmentPolicy.keepVisibleAtEnd);
        }
      });

  /// One of the six, or null for "like the phone": the whole app switches at once and the server is told (the kit
  /// sends PUT /me/locale when signed in); the row closes.
  Future<void> _choose(String? language) async {
    setState(() => _languages = false);
    final kit = this.kit;
    try {
      if (kit != null) {
        await kit.chooseLanguage(language);
      } else {
        await splitLocale.choose(language);
      }
    } catch (_) {
      // the phone shows the language already; the server learns it at the next start
    }
  }

  ColorScheme get _colors => Theme.of(context).colorScheme;
  Color get _card => _colors.onSurface.withValues(alpha: .055);
  Color get _grey => _colors.onSurface.withValues(alpha: .55);
  static const _green = Color(0xff2bc653);

  /// One language, big: its own name in full, 48 px tall; the chosen one in Split's green with a check.
  Widget _languageButton(String? language, String label) {
    final chosen = splitLocale.choice == language;
    final ink = chosen ? Colors.white : _colors.onSurface;
    return Material(
        key: Key('language-button-${language ?? 'phone'}'),
        color: chosen ? _green : _colors.onSurface.withValues(alpha: .08),
        borderRadius: BorderRadius.circular(14),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
            onTap: () => _choose(language),
            child: SizedBox(
                height: 48,
                child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 8),
                    // the full name always: a narrow column shrinks the words a little rather than cutting them
                    child: Center(
                        child: FittedBox(
                            fit: BoxFit.scaleDown,
                            child: Row(mainAxisSize: MainAxisSize.min, children: [
                              if (chosen) ...[Icon(Icons.check, size: 18, color: ink), const SizedBox(width: 4)],
                              Text(label,
                                  maxLines: 1,
                                  style: TextStyle(color: ink, fontSize: 15.5, fontWeight: FontWeight.w600)),
                            ])))))));
  }

  /// Like the phone across the top, then the six in two columns, each under its own name.
  Widget _languageButtons() {
    const gap = 8.0;
    return Column(key: const Key('drawer-language-buttons'), children: [
      SizedBox(width: double.infinity, child: _languageButton(null, tr('lang.phone_chip'))),
      for (var i = 0; i < kitLanguages.length; i += 2) ...[
        const SizedBox(height: gap),
        Row(children: [
          Expanded(child: _languageButton(kitLanguages[i], languageNames[kitLanguages[i]]!)),
          const SizedBox(width: gap),
          Expanded(child: _languageButton(kitLanguages[i + 1], languageNames[kitLanguages[i + 1]]!)),
        ]),
      ],
    ]);
  }

  /// "Language: Română · like the phone"; a tap opens the seven language buttons in place (no new screen).
  Widget _languageSwitcher() => Material(
      key: const Key('drawer-language'),
      color: _card,
      borderRadius: BorderRadius.circular(15),
      clipBehavior: Clip.antiAlias,
      child: Column(children: [
        InkWell(
            key: const Key('drawer-language-row'),
            onTap: _toggleLanguages,
            child: Padding(
                padding: const EdgeInsets.fromLTRB(18, 14, 12, 14),
                child: Row(children: [
                  Icon(Icons.translate, color: _grey),
                  const SizedBox(width: 16),
                  Expanded(
                      child: Text(
                          [
                            tr('lang.label', {'language': splitLocale.name(splitLocale.current)}),
                            if (splitLocale.choice == null) tr('lang.like_phone'),
                          ].join(' · '),
                          maxLines: 2,
                          style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: _colors.onSurface))),
                  Icon(_languages ? Icons.expand_less : Icons.expand_more, color: _grey),
                ]))),
        AnimatedSize(
            duration: const Duration(milliseconds: 220),
            curve: Curves.easeOutCubic,
            child: _languages
                ? Padding(key: _buttons, padding: const EdgeInsets.fromLTRB(14, 0, 14, 14), child: _languageButtons())
                : const SizedBox(width: double.infinity)),
      ]));

  Widget _avatar() => Container(
      width: 64,
      height: 64,
      alignment: Alignment.center,
      decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: _green, width: 2)),
      child: Container(
          width: 58,
          height: 58,
          alignment: Alignment.center,
          decoration: BoxDecoration(color: _colors.onSurface.withValues(alpha: .08), shape: BoxShape.circle),
          child: Text(_name.trim().isEmpty ? '?' : String.fromCharCodes(_name.trim().runes.take(1)).toUpperCase(),
              style: TextStyle(color: _colors.onSurface, fontSize: 25, fontWeight: FontWeight.w700, height: 1))));

  Widget _group(List<Widget> rows) => Material(
      color: _card,
      borderRadius: BorderRadius.circular(15),
      clipBehavior: Clip.antiAlias,
      child: Column(children: [
        for (var i = 0; i < rows.length; i++) ...[
          if (i > 0) Divider(height: 1, thickness: 1, indent: 56, color: _colors.onSurface.withValues(alpha: .08)),
          rows[i],
        ],
      ]));

  Widget _row(Key key, IconData icon, String title, String subtitle, VoidCallback onTap, {Color? color}) => InkWell(
      key: key,
      onTap: onTap,
      child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 14, 12, 14),
          child: Row(children: [
            Icon(icon, color: color ?? _grey),
            const SizedBox(width: 16),
            Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(title,
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: color ?? _colors.onSurface)),
              if (subtitle.isNotEmpty) ...[
                const SizedBox(height: 2),
                Text(subtitle,
                    maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(color: _grey, fontSize: 13)),
              ],
            ])),
            if (color == null) Icon(Icons.chevron_right, color: _grey),
          ])));

  @override
  Widget build(BuildContext context) {
    final kit = this.kit;
    return Drawer(
        key: const Key('you-drawer'),
        width: widget.width ?? MediaQuery.sizeOf(context).width * 0.85,
        backgroundColor: Theme.of(context).scaffoldBackgroundColor,
        surfaceTintColor: Colors.transparent,
        shape: const RoundedRectangleBorder(borderRadius: BorderRadius.horizontal(right: Radius.circular(24))),
        child: SafeArea(
            child: Column(children: [
          Expanded(
              child: ListView(padding: const EdgeInsets.fromLTRB(16, 12, 16, 12), children: [
            Padding(
                padding: const EdgeInsets.fromLTRB(4, 8, 4, 22),
                child: Row(children: [
                  _avatar(),
                  const SizedBox(width: 16),
                  Expanded(
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(_name,
                        key: const Key('drawer-name'),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(color: _colors.onSurface, fontSize: 21, fontWeight: FontWeight.w700)),
                    if (_email.isNotEmpty) ...[
                      const SizedBox(height: 3),
                      Text.rich(
                          TextSpan(children: [
                            TextSpan(text: _email),
                            if (_methods != null)
                              TextSpan(
                                  text:
                                      ' · ${_confirmed ? splitLocale.t('confirmed') : splitLocale.t('not_confirmed')}',
                                  style: TextStyle(color: _confirmed ? _green : splitPalette.amber)),
                          ]),
                          maxLines: 2,
                          style: TextStyle(color: _grey, fontSize: 14)),
                    ],
                  ])),
                ])),
            _group([
              if (kit != null)
                _row(const Key('you-account'), Icons.person_outline, splitLocale.t('account'), tr('drawer.account_line'),
                    () => _open((route) => splitAccountScreen(route, kit))),
              _row(const Key('you-groups'), Icons.receipt_long_outlined, tr('drawer.groups'), tr('drawer.groups_line'),
                  _close),
              _row(const Key('you-settings'), Icons.settings_outlined, tr('nav.settings'), tr('drawer.settings_line'), () {
                _close();
                widget.onSettings();
              }),
            ]),
            // the language, switched right here
            Padding(padding: const EdgeInsets.only(top: 18), child: _languageSwitcher()),
          ])),
          // pinned at the bottom: Log out, and under it, small, Delete account
          Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
              child: _group([
                _row(const Key('you-sign-out'), Icons.logout, splitLocale.t('log_out'), '', () => logOut(context, kit),
                    color: splitPalette.red),
              ])),
          if (kit != null)
            TextButton(
                key: const Key('you-delete'),
                style: TextButton.styleFrom(foregroundColor: _grey, textStyle: const TextStyle(fontSize: 13)),
                onPressed: () => _open((_) => DeleteAccountScreen(kit: kit, hasPassword: _hasPassword, linked: _linked)),
                child: Text(splitLocale.t('delete_account')))
          else
            const SizedBox(height: 12),
        ])));
  }
}
