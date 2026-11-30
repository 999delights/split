import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

import 'account.dart' as account;
import 'app_config.dart';
import 'environment_banner.dart';
import 'split_drawer.dart';
import 'strings.dart';

part 'legacy_group.dart';

const green = Color(0xff2bc653);
const debtRed = Color(0xffc34742);
const creditGreen = Color(0xff649767);
const splitPurple = Color(0xffaf52de);
const splitBlue = Color(0xff007aff);
const legacyColors = <String, Color>{
  'Cgroup11': Color(0xff8b8b8a),
  'Cgroup10': Color(0xff46c691),
  'Cgroup8': Color(0xff5fbcac),
  'Cgroup9': Color(0xff089be1),
  'Cgroup2': Color(0xff568070),
  'Cgroup3': Color(0xff986449),
  'Cgroup5': Color(0xff649767),
  'Cgroup4': Color(0xffbd7780),
  'Cgroup16': Color(0xffaa7942),
  'Cgroup1': Color(0xff829bb2),
  'Cgroup12': Color(0xff3f667e),
  'Cgroup13': Color(0xffbfbc77),
  'Cgroup15': Color(0xff009193),
  'Cgroup14': Color(0xff4b4e12),
  'Cgroup6': Color(0xffa7ac00),
  'Cgroup7': Color(0xff88a3ff),
};
final appearance = ValueNotifier<ThemeMode>(ThemeMode.system);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await splitLocale.load(); // the language chosen on this phone, if any
  } catch (_) {
    // the phone's language then
  }
  runApp(const SplitApp());
}

class SplitApp extends StatelessWidget {
  const SplitApp({super.key, this.home, this.environment = splitEnvironment});

  /// Tests and screenshots open another first screen.
  final Widget? home;

  /// The environment of the build (APP_ENV): DEV and STG builds show their strip on every screen.
  final String environment;

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<ThemeMode>(
    valueListenable: appearance,
    builder: (c, mode, _) => MaterialApp(
      title: 'split paper',
      debugShowCheckedModeBanner: false,
      themeMode: mode,
      theme: theme(Brightness.light),
      darkTheme: theme(Brightness.dark),
      // the DEV / STG strip wraps every route, sheet and dialog; production shows none
      builder: (context, child) => EnvironmentBanner(
        environment: environment,
        child: SplitLanguage(child: child ?? const SizedBox()),
      ),
      home: home ?? const Welcome(),
    ),
  );
  ThemeData theme(Brightness b) => ThemeData(
    brightness: b,
    useMaterial3: false,
    scaffoldBackgroundColor: b == Brightness.light
        ? Colors.white
        : Colors.black,
    primaryColor: green,
    textTheme:
        (b == Brightness.light
                ? Typography.blackCupertino
                : Typography.whiteCupertino)
            .apply(
              bodyColor: b == Brightness.light ? Colors.black : Colors.white,
              displayColor: b == Brightness.light ? Colors.black : Colors.white,
            ),
    colorScheme: ColorScheme.fromSeed(
      seedColor: green,
      brightness: b,
    ).copyWith(onSurface: b == Brightness.light ? Colors.black : Colors.white),
    appBarTheme: AppBarTheme(
      backgroundColor: b == Brightness.light ? Colors.white : Colors.black,
      foregroundColor: b == Brightness.light ? Colors.black : Colors.white,
      elevation: 0,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: b == Brightness.light
          ? const Color(0xffdedee0)
          : const Color(0xff292929),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide.none,
      ),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: green,
        foregroundColor: Colors.white,
        elevation: 0,
        minimumSize: const Size(double.infinity, 44),
      ),
    ),
  );
}

/// Redraws every open screen when the language changes (the drawer's switcher): the words of a screen are read from
/// lib/strings at each build, so the screens below stay where they are and only their words change.
class SplitLanguage extends StatefulWidget {
  const SplitLanguage({super.key, required this.child});
  final Widget child;

  @override
  State<SplitLanguage> createState() => _SplitLanguageState();
}

class _SplitLanguageState extends State<SplitLanguage> {
  late String _shown;

  @override
  void initState() {
    super.initState();
    _shown = splitLocale.current;
    splitLocale.addListener(_changed);
  }

  @override
  void dispose() {
    splitLocale.removeListener(_changed);
    super.dispose();
  }

  void _changed() {
    if (!mounted || splitLocale.current == _shown) return;
    _shown = splitLocale.current;
    void redraw(Element element) {
      element.markNeedsBuild();
      element.visitChildren(redraw);
    }

    (context as Element).visitChildren(redraw);
  }

  @override
  Widget build(BuildContext context) => widget.child;
}

/// An answer of the groups API (/api/v1) that is an error: the server's own words, or none.
class ApiFailure implements Exception {
  const ApiFailure([this.text]);
  final String? text;
  @override
  String toString() => text ?? tr('api.failed');
}

class Api {
  Future<Map<String, dynamic>> call(
    String path, [
    Map<String, dynamic>? body,
  ]) async {
    final token = useApplicationIdentity
        ? await account.identity.accessToken()
        : devToken;
    if (token == null || token.isEmpty) {
      throw ApiFailure(tr('api.sign_in'));
    }
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 8);
    try {
      final request = await client.openUrl(
        body == null ? 'GET' : 'POST',
        Uri.parse('$apiBase/api/v1$path'),
      );
      request.headers.set('Authorization', 'Bearer $token');
      if (body != null) {
        request.headers.contentType = ContentType.json;
        request.write(jsonEncode(body));
      }
      final response = await request.close().timeout(
        const Duration(seconds: 10),
      );
      final value =
          jsonDecode(await response.transform(utf8.decoder).join())
              as Map<String, dynamic>;
      if (response.statusCode != 200) {
        throw ApiFailure(value['error']?.toString());
      }
      return value;
    } finally {
      client.close(force: true);
    }
  }
}

String money(dynamic n, [String currency = 'RON']) =>
    '${((n as num) / 100).toStringAsFixed(2).replaceFirst(RegExp(r"\.?0+$"), "")} $currency'
        .trim();

/// What went wrong, in the person's words: the kit's sentence for an account answer, Split's for the rest.
String problem(Object e) {
  if (e is AppAuthFailure) {
    return switch (e.code) {
      'google_not_configured' => tr('welcome.google_not_configured'),
      'apple_not_configured' => tr('welcome.apple_not_configured'),
      'email_delivery_not_configured' => tr('welcome.email_not_configured'),
      _ => splitLocale.error(e.code),
    };
  }
  if (e is SocketException || e is TimeoutException || e is HttpException) {
    return tr('api.offline');
  }
  if (e is ApiFailure) return e.toString();
  if (e is FormatException) return tr('expense.decimals');
  final text = e.toString().replaceFirst('Exception: ', '');
  return text.isEmpty ? tr('api.failed') : text;
}

void message(BuildContext c, Object e) => ScaffoldMessenger.of(
  c,
).showSnackBar(SnackBar(content: Text(e is String ? e : problem(e))));
Widget avatar(String text, {String? asset, String? color, double size = 70}) =>
    Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: legacyColors[color] ?? const Color(0xffe8e8ea),
        shape: asset == null ? BoxShape.circle : BoxShape.rectangle,
        borderRadius: asset == null ? null : BorderRadius.circular(10),
      ),
      alignment: Alignment.center,
      child: asset != null
          ? Image.asset('assets/$asset.png', fit: BoxFit.contain)
          : Text(
              text.isEmpty ? '?' : text[0].toUpperCase(),
              style: TextStyle(fontSize: size * .4, color: Colors.black),
            ),
    );
Widget tile(BuildContext c, List<Widget> children, {VoidCallback? tap}) =>
    InkWell(
      onTap: tap,
      borderRadius: BorderRadius.circular(15),
      child: Container(
        decoration: BoxDecoration(
          color: Theme.of(c).brightness == Brightness.light
              ? Colors.white
              : Colors.black,
          border: Border.all(
            color: Theme.of(c).colorScheme.onSurface,
            width: 1,
          ),
          borderRadius: BorderRadius.circular(15),
        ),
        padding: const EdgeInsets.all(12),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: children,
        ),
      ),
    );

class Welcome extends StatefulWidget {
  const Welcome({super.key, this.kit});

  /// The account (app_kit); the app's own one unless a test gives another.
  final AppKit? kit;

  @override
  State<Welcome> createState() => _WelcomeState();
}

class _WelcomeState extends State<Welcome> {
  bool signIn = false, busy = false;
  AppKit? get kit => widget.kit ?? account.kit;

  @override
  void initState() {
    super.initState();
    if (useApplicationIdentity) {
      WidgetsBinding.instance.addPostFrameCallback((_) async {
        try {
          if (await account.identity.accessToken() != null && mounted) {
            await enter();
          }
        } catch (e) {
          if (mounted) message(context, e);
        }
      });
    } else if (const bool.fromEnvironment('SPLIT_OPEN_PREVIEW')) {
      WidgetsBinding.instance.addPostFrameCallback((_) => enter());
    }
  }

  Future<void> providerLogin(String provider) async {
    final kit = this.kit;
    if (kit == null) return;
    if (provider == 'Email') {
      final signedIn = await Navigator.push<bool>(
        context,
        MaterialPageRoute(
          builder: (c) => SignInScreen(
            kit: kit,
            title: 'split paper',
            initialCreating: !signIn,
            onSignedIn: () => Navigator.pop(c, true),
          ),
        ),
      );
      if (signedIn == true && mounted) await enter();
      return;
    }
    setState(() => busy = true);
    try {
      if (provider == 'Google') {
        await kit.auth.google();
      } else {
        await kit.auth.apple();
      }
      if (kit.auth.signedIn && mounted) {
        await kit.syncLanguage(); // the server learns the language this phone shows
        if (mounted) await enter();
      }
    } catch (e) {
      if (mounted) message(context, e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> enter() async {
    setState(() => busy = true);
    try {
      final data = await Api().call('/state');
      if (mounted) {
        await Navigator.pushReplacement(
          context,
          MaterialPageRoute(builder: (_) => Home(initial: data, kit: kit)),
        );
      }
    } catch (e) {
      if (mounted) message(context, e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  String method(String provider) =>
      provider == 'Email' ? tr('welcome.email') : provider;

  @override
  Widget build(BuildContext c) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              Image.asset('assets/pic1.png', height: 240, fit: BoxFit.contain),
              const Text(
                'split paper',
                style: TextStyle(
                  fontSize: 34,
                  fontWeight: FontWeight.w900,
                  color: Colors.grey,
                ),
              ),
              const SizedBox(height: 20),
              Text(
                tr('welcome.tagline'),
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: Colors.grey,
                ),
              ),
              const SizedBox(height: 35),
              for (final provider in ['Apple', 'Google', 'Email'])
                Padding(
                  padding: const EdgeInsets.only(bottom: 15),
                  child: OutlinedButton(
                    key: Key('welcome-${provider.toLowerCase()}'),
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size(double.infinity, 50),
                      foregroundColor: provider == 'Apple'
                          ? Colors.white
                          : Theme.of(c).colorScheme.onSurface,
                      backgroundColor: provider == 'Apple'
                          ? Colors.black
                          : null,
                      side: BorderSide(
                        color: Theme.of(c).colorScheme.onSurface,
                        width: 1.5,
                      ),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                    ),
                    onPressed: busy
                        ? null
                        : useApplicationIdentity || widget.kit != null
                        ? () => providerLogin(provider)
                        : () => message(
                            c,
                            tr('welcome.not_connected', {
                              'method': method(provider),
                            }),
                          ),
                    child: Row(
                      children: [
                        provider == 'Apple'
                            ? const Icon(Icons.apple)
                            : Image.asset(
                                'assets/${provider == 'Google' ? 'google' : 'email'}.png',
                                width: 25,
                                height: 25,
                              ),
                        Expanded(
                          child: Text(
                            tr(
                              signIn
                                  ? 'welcome.sign_in_with'
                                  : 'welcome.sign_up_with',
                              {'method': method(provider)},
                            ),
                            textAlign: TextAlign.center,
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 16,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              const SizedBox(height: 15),
              Wrap(
                alignment: WrapAlignment.center,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text(
                    signIn
                        ? tr('welcome.no_account')
                        : tr('welcome.have_account'),
                  ),
                  TextButton(
                    onPressed: () => setState(() => signIn = !signIn),
                    child: Text(
                      signIn ? tr('welcome.sign_up') : tr('welcome.sign_in'),
                      style: const TextStyle(color: green),
                    ),
                  ),
                ],
              ),
              if (!useApplicationIdentity && devToken.isNotEmpty)
                TextButton(
                  onPressed: busy ? null : enter,
                  child: Text(
                    busy ? tr('common.loading') : tr('welcome.preview'),
                  ),
                ),
            ],
          ),
        ),
      ),
    ),
  );
}

class Home extends StatefulWidget {
  final Map<String, dynamic> initial;
  const Home({
    super.key,
    required this.initial,
    this.kit,
    this.api,
    this.drawerOpen = false,
    this.languageOpen = false,
  });

  /// The account (app_kit): the avatar, the drawer's account rows and the deletion banner. The app's own one in a
  /// build with Split accounts; tests and screenshots give theirs; none in a build without accounts.
  final AppKit? kit;

  /// The groups API; tests give their own.
  final Api? api;

  /// Opens with the drawer open, and its language buttons (the screenshots).
  final bool drawerOpen, languageOpen;

  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  late Map<String, dynamic> data = widget.initial;
  late final AppKit? kit = widget.kit ?? account.kit;
  late final Api api = widget.api ?? Api();

  /// Home's Scaffold, which holds the drawer.
  final _shell = GlobalKey<ScaffoldState>();

  @override
  void initState() {
    super.initState();
    _account();
    if (widget.drawerOpen) {
      WidgetsBinding.instance.addPostFrameCallback(
        (_) => _shell.currentState?.openDrawer(),
      );
    }
  }

  /// The account as the server has it now: a deletion asked for (the banner), and the language this phone shows.
  Future<void> _account() async {
    final kit = this.kit;
    if (kit == null) return;
    try {
      await kit.auth.me();
      await kit.syncLanguage();
    } catch (_) {
      // offline or signed out meanwhile: the banner and the language wait for the next start
    }
  }

  Future<void> refresh() async {
    try {
      final v = await api.call('/state');
      if (mounted) setState(() => data = v);
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  Future<void> create() async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const CreateGroup()),
    );
    await refresh();
  }

  Future<void> settings() async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => Settings(profile: data['profile'])),
    );
    await refresh();
  }

  String get _nickname => '${data['profile']?['nickname'] ?? ''}';

  /// The top bar: on the left the avatar (the drawer) and New group, each a 48 px target (the avatar 36 px, the icon
  /// 26 px); the split paper name on the right; nothing in the middle.
  static const _barHeight = 60.0, _logoHeight = 24.0, _logoWidth = 112.0;
  static const _logoRight = 16.0, _logoGap = 12.0;

  Widget _avatarButton() => SizedBox(
    width: 48,
    height: 48,
    child: Tooltip(
      message: tr('drawer.you'),
      child: InkWell(
        key: const Key('you-avatar'),
        customBorder: const CircleBorder(),
        onTap: () => _shell.currentState?.openDrawer(),
        child: Center(
          child: IgnorePointer(
            child: kit == null
                ? avatar(_nickname, size: 36)
                : AccountAvatarButton(kit: kit!, size: 36),
          ),
        ),
      ),
    ),
  );

  /// The name at the right of the top bar: drawn by Home over the bar and over the drawer's shade, so it stays where
  /// it is and as bright when the drawer is open (the drawer ends before it). A tap on it closes the drawer.
  Widget _logo(BuildContext c) => Positioned(
    top: MediaQuery.paddingOf(c).top + (_barHeight - _logoHeight) / 2,
    right: _logoRight,
    child: Material(
      type: MaterialType.transparency,
      child: GestureDetector(
      key: const Key('bar-logo'),
      behavior: HitTestBehavior.opaque,
      onTap: () => _shell.currentState?.closeDrawer(),
      child: SizedBox(
        width: _logoWidth,
        height: _logoHeight,
        child: FittedBox(
          fit: BoxFit.scaleDown,
          alignment: Alignment.centerRight,
          child: Text(
            'split paper',
            style: TextStyle(
              fontSize: 22,
              height: 1,
              fontWeight: FontWeight.w900,
              color: Theme.of(c).colorScheme.onSurface,
            ),
          ),
        ),
      ),
    ),
    ),
  );

  @override
  Widget build(BuildContext c) {
    final groups = List<Map<String, dynamic>>.from(data['groups'])
      ..sort((a, b) => groupDate(b).compareTo(groupDate(a)));
    final totals = <String, int>{};
    for (final g in groups) {
      final me = g['my_member_id'];
      if (me == null) continue;
      totals[g['currency']] =
          (totals[g['currency']] ?? 0) + (g['balances'][me] as int);
    }
    final kit = this.kit;
    return Stack(
      fit: StackFit.expand,
      children: [
        Scaffold(
          key: _shell,
          drawer: SplitDrawer(
            kit: kit,
            nickname: _nickname,
            onSettings: settings,
            languageOpen: widget.languageOpen,
            // up to the name, with a small gap: the name is never under the drawer
            width:
                MediaQuery.sizeOf(c).width - _logoRight - _logoWidth - _logoGap,
          ),
          drawerEdgeDragWidth: 28,
          appBar: AppBar(
            automaticallyImplyLeading: false,
            centerTitle: false,
            titleSpacing: 8,
            toolbarHeight: _barHeight,
            backgroundColor: Theme.of(c).brightness == Brightness.light
                ? const Color(0xfff5f5f5)
                : const Color(0xff151515),
            title: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                _avatarButton(),
                IconButton(
                  key: const Key('new-group'),
                  tooltip: tr('home.new_group'),
                  iconSize: 26,
                  onPressed: create,
                  icon: const Icon(CupertinoIcons.plus),
                ),
              ],
            ),
            bottom: PreferredSize(
              preferredSize: const Size.fromHeight(82),
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    for (final e in totals.entries)
                      Text(
                        e.value == 0
                            ? tr('home.settled')
                            : '${e.value < 0 ? tr('home.you_owe') : tr('home.owed')}\n${money(e.value.abs(), totals.length == 1 ? '' : e.key)}',
                        style: const TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
          body: RefreshIndicator(
            onRefresh: refresh,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                // a deletion asked for: the date and Cancel deletion, while the 7 days run
                if (kit != null)
                  DeletionBanner(
                    kit: kit,
                    margin: const EdgeInsets.only(bottom: 14),
                  ),
                if (groups.isEmpty) ...[
                  SizedBox(height: MediaQuery.sizeOf(c).height * .2),
                  Center(
                    child: IconButton(
                      iconSize: 65,
                      icon: const Icon(
                        CupertinoIcons.plus_circle,
                        color: green,
                      ),
                      onPressed: create,
                    ),
                  ),
                  Center(child: Text(tr('home.first_group'))),
                ] else ...[
                  const SizedBox(height: 8),
                  GridView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    gridDelegate:
                        const SliverGridDelegateWithFixedCrossAxisCount(
                          crossAxisCount: 2,
                          crossAxisSpacing: 20,
                          mainAxisSpacing: 20,
                          mainAxisExtent: 180,
                        ),
                    itemCount: groups.length,
                    itemBuilder: (c, i) {
                      final g = groups[i];
                      return tile(
                        c,
                        [
                          Text(
                            g['name'],
                            maxLines: 2,
                            textAlign: TextAlign.center,
                            style: const TextStyle(
                              fontSize: 22,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          Text(
                            trn('home.users', (g['members'] as List).length),
                            style: const TextStyle(fontSize: 17),
                          ),
                          Text(
                            trn(
                              'home.payments',
                              (g['expenses'] as List).length,
                            ),
                            style: const TextStyle(fontSize: 17),
                          ),
                          const SizedBox(height: 10),
                          avatar(
                            g['name'],
                            asset: 'group${g['icon']}',
                            color: g['color'],
                            size: 35,
                          ),
                        ],
                        tap: () async {
                          await Navigator.push(
                            c,
                            MaterialPageRoute(
                              builder: (_) => GroupPage(group: g),
                            ),
                          );
                          await refresh();
                        },
                      );
                    },
                  ),
                ],
              ],
            ),
          ),
        ),
        _logo(c),
      ],
    );
  }
}

class CreateGroup extends StatefulWidget {
  const CreateGroup({super.key});
  @override
  State<CreateGroup> createState() => _CreateGroupState();
}

class _CreateGroupState extends State<CreateGroup> {
  final name = TextEditingController();
  int icon = 1;
  String currency = 'RON';
  bool busy = false;
  @override
  void dispose() {
    name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext c) => Scaffold(
    appBar: AppBar(
      automaticallyImplyLeading: false,
      centerTitle: true,
      title: Text(
        tr('group.new_title'),
        style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(c),
          child: Text(tr('common.cancel')),
        ),
      ],
    ),
    body: LayoutBuilder(
      builder: (c, bounds) => SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: ConstrainedBox(
          constraints: BoxConstraints(
            minHeight: (bounds.maxHeight - 40).clamp(0, double.infinity),
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              GridView.count(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                crossAxisCount: 5,
                childAspectRatio: (MediaQuery.sizeOf(c).width - 88) / 5 / 52,
                mainAxisSpacing: 12,
                crossAxisSpacing: 12,
                children: [
                  for (int i = 1; i <= 20; i++)
                    InkWell(
                      onTap: () => setState(() => icon = i),
                      child: Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          border: icon == i
                              ? Border.all(
                                  color: Theme.of(c).colorScheme.onSurface,
                                  width: 2,
                                )
                              : null,
                        ),
                        child: Image.asset('assets/group$i.png'),
                      ),
                    ),
                ],
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 35),
                  Text(
                    tr('group.name_question'),
                    style: TextStyle(fontSize: 25, fontWeight: FontWeight.w800),
                  ),
                  const SizedBox(height: 16),
                  TextField(
                    controller: name,
                    autofocus: true,
                    onChanged: (_) => setState(() {}),
                    style: const TextStyle(fontSize: 25, color: splitPurple),
                    decoration: const InputDecoration(
                      filled: false,
                      border: UnderlineInputBorder(),
                    ),
                  ),
                  DropdownButton<String>(
                    value: currency,
                    items: [
                      for (final x in ['RON', 'EUR', 'USD', 'GBP'])
                        DropdownMenuItem(value: x, child: Text(x)),
                    ],
                    onChanged: (v) => setState(() => currency = v!),
                  ),
                  const SizedBox(height: 25),
                  ElevatedButton(
                    onPressed: busy || name.text.trim().isEmpty
                        ? null
                        : () async {
                            setState(() => busy = true);
                            try {
                              await Api().call('/groups', {
                                'name': name.text,
                                'icon': icon,
                                'currency': currency,
                              });
                              if (c.mounted) Navigator.pop(c);
                            } catch (e) {
                              if (c.mounted) message(c, e);
                            } finally {
                              if (mounted) setState(() => busy = false);
                            }
                          },
                    child: Text(tr('common.create')),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class ExpenseForm extends StatefulWidget {
  final Map<String, dynamic> group;
  final Map<String, dynamic>? expense;
  final String? initialPayer;
  const ExpenseForm({
    super.key,
    required this.group,
    this.expense,
    this.initialPayer,
  });
  @override
  State<ExpenseForm> createState() => _ExpenseFormState();
}

class _ExpenseFormState extends State<ExpenseForm> {
  late final name = TextEditingController(text: widget.expense?['name']);
  late final amount = TextEditingController(
    text: widget.expense == null ? '' : money(widget.expense!['amount'], ''),
  );
  late String? payer =
      widget.expense?['payer'] ??
      widget.initialPayer ??
      widget.group['my_member_id'];
  late final Map<String, TextEditingController> shares = {
    for (final m in widget.group['members'])
      m['id']: TextEditingController(
        text: widget.expense == null
            ? ''
            : money(widget.expense!['shares'][m['id']] ?? 0, ''),
      ),
  };
  late final Set<String> selected = widget.expense == null
      ? <String>{}
      : (widget.expense!['shares'] as Map).entries
            .where((e) => (e.value as num) > 0)
            .map((e) => e.key.toString())
            .toSet();
  final Set<String> manual = {};
  late int step = widget.expense == null ? 0 : 2;
  bool busy = false;
  @override
  void dispose() {
    name.dispose();
    amount.dispose();
    for (final x in shares.values) {
      x.dispose();
    }
    super.dispose();
  }

  int get total => parseMinor(amount.text);
  int get assigned => shares.entries
      .where((e) => selected.contains(e.key))
      .fold(
        0,
        (n, e) => n + (e.value.text.isEmpty ? 0 : parseMinor(e.value.text)),
      );
  bool get validSplit {
    try {
      return selected.isNotEmpty && assigned == total && total > 0;
    } catch (_) {
      return false;
    }
  }

  void redistribute() {
    try {
      final fixed = {
        for (final id in manual.where(selected.contains))
          id: shares[id]!.text.isEmpty ? 0 : parseMinor(shares[id]!.text),
      };
      final result = allocateShares(total, selected.toList(), fixed);
      for (final e in shares.entries) {
        if (!manual.contains(e.key)) {
          e.value.text = selected.contains(e.key)
              ? money(result[e.key] ?? 0, '')
              : '';
        }
      }
    } catch (_) {
      /* Keep entered values visible; confirmation stays disabled. */
    }
  }

  void toggle(String id) {
    setState(() {
      if (!selected.add(id)) {
        selected.remove(id);
        shares[id]!.clear();
      }
      manual.remove(id);
      redistribute();
    });
  }

  void next() {
    try {
      if (step == 0 && name.text.trim().isEmpty) return;
      if (step == 1 && total <= 0) {
        message(context, tr('expense.amount_zero'));
        return;
      }
      if (step == 1 && !validSplit) {
        manual.clear();
        redistribute();
      }
      if (step == 2 && !validSplit) return;
      FocusScope.of(context).unfocus();
      setState(() => step++);
    } catch (e) {
      message(context, e);
    }
  }

  Widget action(String label, VoidCallback? press) => Padding(
    padding: const EdgeInsets.fromLTRB(20, 10, 20, 16),
    child: SizedBox(
      width: double.infinity,
      height: 50,
      child: ElevatedButton(
        style: ElevatedButton.styleFrom(
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
        onPressed: press,
        child: Text(
          label,
          style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
        ),
      ),
    ),
  );
  Widget heading(Widget child) => Padding(
    padding: const EdgeInsets.fromLTRB(16, 16, 16, 30),
    child: Align(
      alignment: Alignment.centerLeft,
      child: DefaultTextStyle(
        style: TextStyle(
          fontSize: 25,
          fontWeight: FontWeight.w800,
          color: Theme.of(context).colorScheme.onSurface,
        ),
        child: child,
      ),
    ),
  );
  Future<void> save() async {
    if (!validSplit || payer == null) return;
    setState(() => busy = true);
    try {
      await Api().call(
        '/groups/${widget.group['id']}/expenses${widget.expense == null ? '' : '/${widget.expense!['id']}'}',
        {
          'name': name.text,
          'amount': total,
          'payer': payer,
          'shares': {
            for (final id in selected) id: parseMinor(shares[id]!.text),
          },
        },
      );
      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) message(context, e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext c) => Scaffold(
    appBar: AppBar(
      leadingWidth: 80,
      leading: TextButton(
        onPressed: () {
          if (step == 0) {
            Navigator.pop(c);
          } else {
            setState(() => step--);
          }
        },
        child: Text(tr('common.back'), style: const TextStyle(color: Colors.grey)),
      ),
      title: Text(
        step == 3 ? tr('expense.review') : tr('expense.title'),
        style: const TextStyle(fontSize: 17),
      ),
      centerTitle: true,
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(c),
          child: Text(tr('common.cancel'), style: const TextStyle(color: Colors.grey)),
        ),
      ],
    ),
    body: SafeArea(
      child: step < 2
          ? Column(
              children: [
                const Spacer(),
                heading(
                  step == 0
                      ? Text(tr('expense.what_for'))
                      : Text.rich(
                          TextSpan(
                            children: trSpans(
                              'expense.how_much',
                              'name',
                              name.text.trim(),
                              style: const TextStyle(color: splitPurple),
                            ),
                          ),
                        ),
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: TextField(
                    key: ValueKey(step),
                    controller: step == 0 ? name : amount,
                    autofocus: true,
                    keyboardType: step == 0
                        ? TextInputType.text
                        : const TextInputType.numberWithOptions(decimal: true),
                    textAlign: step == 0 ? TextAlign.left : TextAlign.center,
                    style: TextStyle(
                      fontSize: step == 0 ? 25 : 30,
                      color: splitPurple,
                      fontWeight: step == 0 ? FontWeight.w500 : FontWeight.w800,
                    ),
                    decoration: InputDecoration(
                      filled: false,
                      hintText: step == 0 ? tr('expense.hint') : '0',
                      border: step == 0
                          ? const UnderlineInputBorder()
                          : InputBorder.none,
                      suffixIcon: step == 0
                          ? IconButton(
                              onPressed: () {
                                name.clear();
                                setState(() {});
                              },
                              icon: const Icon(
                                CupertinoIcons.clear_circled_solid,
                                color: Colors.grey,
                                size: 18,
                              ),
                            )
                          : null,
                    ),
                    onTap: () {
                      final controller = step == 0 ? name : amount;
                      controller.selection = TextSelection(
                        baseOffset: 0,
                        extentOffset: controller.text.length,
                      );
                    },
                    textInputAction: step == 0
                        ? TextInputAction.next
                        : TextInputAction.done,
                    onSubmitted: (_) => next(),
                    onChanged: (_) => setState(() {}),
                  ),
                ),
                action(
                  tr('common.continue'),
                  (step == 0
                          ? name.text.trim().isNotEmpty
                          : amount.text.isNotEmpty)
                      ? next
                      : null,
                ),
              ],
            )
          : step == 2
          ? Column(
              children: [
                Row(
                  children: [
                    Expanded(
                      child: heading(
                        Text.rich(
                          TextSpan(
                            children: trSpans(
                              'expense.splitting',
                              'amount',
                              amount.text,
                              style: const TextStyle(color: splitPurple),
                            ),
                          ),
                        ),
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.all(16),
                      child: CupertinoSwitch(
                        value: selected.length == shares.length,
                        onChanged: (v) {
                          setState(() {
                            selected.clear();
                            manual.clear();
                            if (v) selected.addAll(shares.keys);
                            redistribute();
                          });
                        },
                      ),
                    ),
                  ],
                ),
                Expanded(
                  child: GridView.count(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    crossAxisCount: 2,
                    crossAxisSpacing: 20,
                    mainAxisSpacing: 20,
                    childAspectRatio:
                        (MediaQuery.sizeOf(c).width - 52) / 2 / 180,
                    children: [
                      for (final m in widget.group['members'])
                        GestureDetector(
                          onTap: () => toggle(m['id']),
                          child: AnimatedContainer(
                            duration: const Duration(milliseconds: 180),
                            decoration: BoxDecoration(
                              color: selected.contains(m['id'])
                                  ? splitBlue.withValues(alpha: .15)
                                  : Colors.white.withValues(alpha: .15),
                              borderRadius: BorderRadius.circular(15),
                              border: Border.all(
                                color: Colors.grey.withValues(alpha: .3),
                                width: 2,
                              ),
                            ),
                            child: Stack(
                              children: [
                                Center(
                                  child: Column(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Stack(
                                        clipBehavior: Clip.none,
                                        children: [
                                          memberAvatar(
                                            m,
                                            widget.group,
                                            size: 65,
                                          ),
                                          if (selected.contains(m['id']))
                                            Positioned(
                                              right: -3,
                                              bottom: -3,
                                              child: Container(
                                                width: 25,
                                                height: 25,
                                                decoration: const BoxDecoration(
                                                  color: splitBlue,
                                                  shape: BoxShape.circle,
                                                ),
                                                child: const Icon(
                                                  CupertinoIcons.check_mark,
                                                  color: Colors.white,
                                                  size: 15,
                                                ),
                                              ),
                                            ),
                                        ],
                                      ),
                                      const SizedBox(height: 8),
                                      Text(
                                        memberName(widget.group, m['id']),
                                        style: const TextStyle(
                                          fontSize: 18,
                                          fontWeight: FontWeight.w500,
                                        ),
                                      ),
                                      Padding(
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 40,
                                        ),
                                        child: TextField(
                                          key: ValueKey('share-${m['id']}'),
                                          controller: shares[m['id']],
                                          onTap: () {
                                            final value = shares[m['id']]!;
                                            value.selection = TextSelection(
                                              baseOffset: 0,
                                              extentOffset: value.text.length,
                                            );
                                          },
                                          enabled: selected.contains(m['id']),
                                          textAlign: TextAlign.center,
                                          keyboardType:
                                              const TextInputType.numberWithOptions(
                                                decimal: true,
                                              ),
                                          style: const TextStyle(
                                            fontSize: 17,
                                            fontWeight: FontWeight.w800,
                                            color: splitPurple,
                                          ),
                                          decoration: const InputDecoration(
                                            filled: false,
                                            hintText: '0',
                                            isDense: true,
                                            contentPadding: EdgeInsets.only(
                                              top: 12,
                                              bottom: 8,
                                            ),
                                            border: UnderlineInputBorder(),
                                          ),
                                          onChanged: (_) {
                                            setState(() {
                                              manual.add(m['id']);
                                              redistribute();
                                            });
                                          },
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                                Positioned(
                                  right: 16,
                                  bottom: 25,
                                  child: Text(
                                    '.',
                                    style: TextStyle(
                                      fontSize: 30,
                                      fontWeight: FontWeight.w600,
                                      color: manual.contains(m['id'])
                                          ? Colors.red
                                          : Colors.grey,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
                action(
                  selected.isEmpty
                      ? tr('expense.split')
                      : tr('expense.split_with', {'n': selected.length}),
                  validSplit ? next : null,
                ),
              ],
            )
          : Column(
              children: [
                const SizedBox(height: 45),
                PaymentSummary(
                  group: widget.group,
                  expense: {
                    'name': name.text.trim(),
                    'amount': total,
                    'payer': payer,
                    'shares': {
                      for (final id in selected)
                        id: parseMinor(shares[id]!.text),
                    },
                  },
                  review: true,
                  onPayerChanged: (id) => setState(() => payer = id),
                ),
                Expanded(
                  child: PaymentShares(
                    group: widget.group,
                    expense: {
                      'payer': payer,
                      'amount': total,
                      'shares': {
                        for (final id in selected)
                          id: parseMinor(shares[id]!.text),
                      },
                    },
                  ),
                ),
                action(
                  busy ? tr('common.saving') : tr('common.confirm'),
                  busy || payer == null ? null : save,
                ),
              ],
            ),
    ),
  );
}

int parseMinor(String raw) {
  final v = raw.trim().replaceAll(',', '.');
  if (!RegExp(r'^\d+([.]\d{1,2})?$').hasMatch(v)) {
    throw const FormatException('Use up to two decimal places');
  }
  final p = v.split('.');
  return int.parse(p[0]) * 100 +
      (p.length == 1 ? 0 : int.parse(p[1].padRight(2, '0')));
}

Map<String, int> allocateShares(
  int total,
  List<String> selected,
  Map<String, int> fixed,
) {
  if (total <= 0 ||
      !fixed.keys.every(selected.contains) ||
      fixed.values.any((v) => v < 0)) {
    throw const FormatException('Invalid split');
  }
  final remaining = total - fixed.values.fold(0, (a, b) => a + b);
  final free = selected.where((id) => !fixed.containsKey(id)).toList();
  if (remaining < 0) throw const FormatException('Shares exceed total');
  final result = Map<String, int>.from(fixed);
  for (int i = 0; i < free.length; i++) {
    result[free[i]] =
        remaining ~/ free.length + (i < remaining % free.length ? 1 : 0);
  }
  return result;
}

class GroupSettings extends StatefulWidget {
  final Map<String, dynamic> group;
  const GroupSettings({super.key, required this.group});
  @override
  State<GroupSettings> createState() => _GroupSettingsState();
}

class _GroupSettingsState extends State<GroupSettings> {
  late Map<String, dynamic> group = widget.group;
  Future<void> reload() async {
    final state = await Api().call('/state');
    if (mounted) {
      setState(
        () => group = Map<String, dynamic>.from(
          (state['groups'] as List).firstWhere((g) => g['id'] == group['id']),
        ),
      );
    }
  }

  Future<void> editIcon() async {
    final icon = await showModalBottomSheet<int>(
      context: context,
      showDragHandle: true,
      builder: (c) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: GridView.count(
            shrinkWrap: true,
            crossAxisCount: 5,
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            children: [
              for (int i = 1; i <= 20; i++)
                InkWell(
                  onTap: () => Navigator.pop(c, i),
                  child: Container(
                    decoration: BoxDecoration(
                      border: i == group['icon']
                          ? Border.all(
                              color: Theme.of(c).colorScheme.onSurface,
                              width: 2,
                            )
                          : null,
                    ),
                    child: Image.asset('assets/group$i.png'),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
    if (icon == null) return;
    try {
      await Api().call('/groups/${group['id']}/settings', {
        'name': group['name'],
        'icon': icon,
      });
      await reload();
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  Future<void> createMember() async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        fullscreenDialog: true,
        builder: (_) => NameEditor(
          title: tr('member.new_title'),
          prompt: tr('member.prompt'),
          hint: tr('member.hint'),
          action: tr('common.create'),
          save: (value) async {
            await Api().call('/groups/${group['id']}/members', {'name': value});
          },
        ),
      ),
    );
    try {
      await reload();
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  Future<void> remove() async {
    final yes = await showModalBottomSheet<bool>(
      context: context,
      showDragHandle: true,
      builder: (c) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  tr('group.delete'),
                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 24),
                child: Text(tr('group.delete_text')),
              ),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.red,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                onPressed: () => Navigator.pop(c, true),
                child: Text(tr('group.delete')),
              ),
              TextButton(
                onPressed: () => Navigator.pop(c, false),
                child: Text(tr('common.cancel')),
              ),
            ],
          ),
        ),
      ),
    );
    if (yes != true) return;
    try {
      await Api().call('/groups/${group['id']}/delete', {});
      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) message(context, e);
    }
  }

  @override
  Widget build(BuildContext c) => Scaffold(
    appBar: AppBar(
      leading: IconButton(
        tooltip: tr('common.back'),
        icon: const Icon(CupertinoIcons.chevron_left),
        onPressed: () => Navigator.pop(c),
      ),
      actions: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Text(
            shortDate(groupDate(group)),
            style: const TextStyle(fontSize: 15),
          ),
        ),
      ],
    ),
    body: ListView(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      children: [
        Align(
          alignment: Alignment.centerRight,
          child: Text(trn('home.payments', (group['expenses'] as List).length)),
        ),
        const SizedBox(height: 8),
        Align(
          alignment: Alignment.centerRight,
          child: Text(trn('home.users', (group['members'] as List).length)),
        ),
        const SizedBox(height: 16),
        Center(
          child: InkWell(
            onTap: editIcon,
            child: avatar(
              group['name'],
              asset: 'group${group['icon']}',
              color: group['color'],
              size: 55,
            ),
          ),
        ),
        Center(
          child: TextButton(
            onPressed: () async {
              await Navigator.push(
                c,
                MaterialPageRoute(
                  builder: (_) => NameEditor(
                    title: tr('group.name_title'),
                    prompt: tr('group.name_question'),
                    initial: group['name'],
                    save: (value) async {
                      await Api().call('/groups/${group['id']}/settings', {
                        'name': value,
                      });
                    },
                  ),
                ),
              );
              try {
                await reload();
              } catch (e) {
                if (c.mounted) message(c, e);
              }
            },
            child: Text(
              group['name'],
              style: TextStyle(
                color: Theme.of(c).colorScheme.onSurface,
                fontWeight: FontWeight.w300,
              ),
            ),
          ),
        ),
        const SizedBox(height: 16),
        _settingsCard(c, [
          ListTile(
            title: Text(tr('settings.push')),
            trailing: const Icon(CupertinoIcons.chevron_right, size: 16),
            onTap: () => showNotConnected(c, tr('settings.push')),
          ),
        ]),
        const SizedBox(height: 40),
        Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () => showNotConnected(
                  c,
                  tr('group.invitations'),
                  tr('group.invitations_soon'),
                ),
                style: OutlinedButton.styleFrom(
                  foregroundColor: Theme.of(c).colorScheme.onSurface,
                  minimumSize: const Size(0, 42),
                  side: const BorderSide(color: Colors.grey),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      tr('group.invite'),
                      style: const TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(width: 5),
                    const Icon(CupertinoIcons.paperplane, size: 17),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: OutlinedButton(
                onPressed: createMember,
                style: OutlinedButton.styleFrom(
                  foregroundColor: Theme.of(c).colorScheme.onSurface,
                  minimumSize: const Size(0, 42),
                  side: const BorderSide(color: Colors.grey),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      tr('common.create'),
                      style: const TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(width: 5),
                    const Icon(CupertinoIcons.plus, size: 17),
                  ],
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 40),
        if (group['role'] == 'owner')
          Center(
            child: TextButton(
              style: TextButton.styleFrom(
                backgroundColor: CupertinoColors.systemRed.withValues(
                  alpha: .1,
                ),
                padding: const EdgeInsets.symmetric(
                  horizontal: 22,
                  vertical: 13,
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(9),
                ),
              ),
              onPressed: remove,
              child: Text(
                tr('group.delete'),
                style: const TextStyle(color: Colors.red, fontSize: 13),
              ),
            ),
          ),
      ],
    ),
  );
}

class NameEditor extends StatefulWidget {
  final String title, prompt, hint, initial;

  /// The button's word (Save when not given).
  final String? action;
  final Future<void> Function(String) save;
  const NameEditor({
    super.key,
    required this.title,
    required this.prompt,
    required this.save,
    this.hint = '',
    this.initial = '',
    this.action,
  });
  @override
  State<NameEditor> createState() => _NameEditorState();
}

class _NameEditorState extends State<NameEditor> {
  late final controller = TextEditingController(text: widget.initial);
  bool busy = false;
  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext c) => Scaffold(
    appBar: AppBar(
      automaticallyImplyLeading: false,
      centerTitle: true,
      title: Text(
        widget.title,
        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(c),
          child: Text(tr('common.cancel')),
        ),
      ],
    ),
    body: SafeArea(
      child: Column(
        children: [
          const Spacer(),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 30),
            child: Align(
              alignment: Alignment.centerLeft,
              child: Text(
                widget.prompt,
                style: const TextStyle(
                  fontSize: 25,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: TextField(
              controller: controller,
              autofocus: true,
              style: const TextStyle(fontSize: 25, color: splitPurple),
              onChanged: (_) => setState(() {}),
              onTap: () => controller.selection = TextSelection(
                baseOffset: 0,
                extentOffset: controller.text.length,
              ),
              decoration: InputDecoration(
                filled: false,
                hintText: widget.hint,
                border: const UnderlineInputBorder(),
                suffixIcon: IconButton(
                  icon: const Icon(
                    CupertinoIcons.clear_circled_solid,
                    size: 18,
                    color: Colors.grey,
                  ),
                  onPressed: () {
                    controller.clear();
                    setState(() {});
                  },
                ),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 10, 20, 16),
            child: SizedBox(
              width: double.infinity,
              height: 50,
              child: ElevatedButton(
                style: ElevatedButton.styleFrom(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                onPressed: busy || controller.text.trim().isEmpty
                    ? null
                    : () async {
                        setState(() => busy = true);
                        try {
                          await widget.save(controller.text.trim());
                          if (c.mounted) Navigator.pop(c);
                        } catch (e) {
                          if (c.mounted) message(c, e);
                        } finally {
                          if (mounted) setState(() => busy = false);
                        }
                      },
                child: Text(
                  busy
                      ? tr('common.saving')
                      : widget.action ?? tr('common.save'),
                ),
              ),
            ),
          ),
        ],
      ),
    ),
  );
}

Widget _settingsCard(BuildContext c, List<Widget> rows) => Container(
  decoration: BoxDecoration(
    color: Theme.of(c).colorScheme.onSurface.withValues(alpha: .055),
    borderRadius: BorderRadius.circular(15),
  ),
  child: Column(children: rows),
);
void showNotConnected(BuildContext c, String feature, [String? text]) =>
    showDialog<void>(
      context: c,
      builder: (d) => AlertDialog(
        title: Text(feature),
        content: Text(text ?? tr('soon.generic')),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(d),
            child: Text(tr('common.ok')),
          ),
        ],
      ),
    );

class Settings extends StatefulWidget {
  final Map profile;
  const Settings({super.key, required this.profile});
  @override
  State<Settings> createState() => _SettingsState();
}

class _SettingsState extends State<Settings> {
  late String nickname = widget.profile['nickname'];
  @override
  Widget build(BuildContext c) => Scaffold(
    appBar: AppBar(
      leading: IconButton(
        tooltip: tr('common.back'),
        icon: const Icon(CupertinoIcons.chevron_left),
        onPressed: () => Navigator.pop(c),
      ),
      title: Text(tr('nav.settings')),
    ),
    body: ListView(
      key: const Key('settings-page'),
      padding: const EdgeInsets.symmetric(horizontal: 20),
      children: [
        Row(
          children: [
            Expanded(
              child: TextButton(
                onPressed: () async {
                  await Navigator.push(
                    c,
                    MaterialPageRoute(
                      builder: (_) => NameEditor(
                        title: tr('settings.nickname'),
                        prompt: tr('settings.your_nickname'),
                        initial: nickname,
                        save: (value) async {
                          await Api().call('/profile', {'nickname': value});
                          if (mounted) setState(() => nickname = value);
                        },
                      ),
                    ),
                  );
                },
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    '@$nickname ✎',
                    style: const TextStyle(fontSize: 25, color: splitBlue),
                  ),
                ),
              ),
            ),
            avatar(nickname, size: 55),
          ],
        ),
        for (final section in ['notifications', 'appearance', 'better']) ...[
          Padding(
            padding: const EdgeInsets.only(top: 20, bottom: 8),
            child: Text(
              tr('settings.$section'),
              style: const TextStyle(fontWeight: FontWeight.w500),
            ),
          ),
          _settingsCard(
            c,
            section == 'notifications'
                ? [
                    ListTile(
                      key: const Key('settings-push'),
                      title: Text(tr('settings.push')),
                      trailing: const Icon(
                        CupertinoIcons.chevron_right,
                        size: 16,
                      ),
                      onTap: () => showNotConnected(c, tr('settings.push')),
                    ),
                    ListTile(
                      title: Text(tr('settings.email')),
                      trailing: const Icon(
                        CupertinoIcons.chevron_right,
                        size: 16,
                      ),
                      onTap: () => showNotConnected(c, tr('settings.email')),
                    ),
                  ]
                : section == 'appearance'
                ? [
                    ListTile(
                      key: const Key('settings-theme'),
                      title: Text(tr('settings.theme')),
                      trailing: const Icon(
                        CupertinoIcons.chevron_right,
                        size: 16,
                      ),
                      onTap: () => showModalBottomSheet(
                        context: c,
                        builder: (d) => SafeArea(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              for (final mode in ThemeMode.values)
                                ListTile(
                                  title: Text(
                                    tr('theme.${mode.name}'),
                                  ),
                                  trailing: appearance.value == mode
                                      ? const Icon(CupertinoIcons.check_mark)
                                      : null,
                                  onTap: () {
                                    appearance.value = mode;
                                    Navigator.pop(d);
                                  },
                                ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ]
                : [
                    ListTile(
                      title: Text(tr('settings.report')),
                      trailing: const Icon(
                        CupertinoIcons.chevron_right,
                        size: 16,
                      ),
                      onTap: () => showNotConnected(c, tr('settings.report')),
                    ),
                  ],
          ),
        ],
      ],
    ),
  );
}
