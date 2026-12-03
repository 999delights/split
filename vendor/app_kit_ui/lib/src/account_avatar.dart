import 'package:flutter/material.dart';

import 'account_screen.dart';
import 'kit.dart';
import 'widgets.dart';

/// The way into the account, for the top right of the app's home: a circle with the initial of the name (or the
/// app's photo) and a ring in the accent colour. It opens the [AccountScreen].
class AccountAvatarButton extends StatelessWidget {
  const AccountAvatarButton({super.key, required this.kit, this.size = 36});
  final AppKit kit;
  final double size;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
      listenable: kit.auth,
      builder: (context, _) {
        final name = '${kit.auth.user?['display_name'] ?? ''}';
        return Semantics(
            button: true,
            label: kit.locale.t('account'),
            child: InkWell(
                key: const Key('account-avatar'),
                customBorder: const CircleBorder(),
                onTap: () => AccountScreen.open(context, kit),
                child: Padding(
                    padding: const EdgeInsets.all(4),
                    child: KitAvatar(
                        palette: kit.palette, name: name, photoUrl: kit.photoUrl?.call(), size: size, ring: true))));
      });
}
