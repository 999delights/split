# Split app flavors

Three flavors, the same shape as Bliss. Each build passes its environment file with `--dart-define-from-file`:

| Flavor | Bundle / applicationId | Config | Server | Marker |
|---|---|---|---|---|
| `dev` | `com.dddcreate.split.dev` ("Split Dev") | `config/development.json` | `https://split-api.dddcreate.com` today; target `https://dev-split-api.dddcreate.com` once it exists | amber DEV strip under the status bar, DEV band on the icon (`AppIcon-Dev`, `android/app/src/dev`) |
| `staging` | `com.dddcreate.split.staging` ("Split Staging") | `config/staging.json` | `https://staging-split-api.dddcreate.com` (not live yet) | sky STG strip, STG band on the icon (`AppIcon-Staging`, `android/app/src/staging`) |
| `prod` | `com.dddcreate.split` ("Split") | `config/production.json` | `https://split-api.dddcreate.com` | none |

Run from apps/mobile:

```sh
flutter test
flutter build ios --simulator --debug --flavor dev --dart-define-from-file=config/development.json
flutter build apk --debug --flavor dev --dart-define-from-file=config/development.json
# simulator screenshots of Home, the drawer and the Account screen (build/screens/*.png)
flutter drive --driver=test_driver/integration_test.dart --target=integration_test/screens_test.dart \
  -d <simulator> --flavor dev --dart-define-from-file=config/development.json --dart-define=LANGS=en,ro
```

`APP_ENV` in the config file chooses the strip (`development` = DEV, `staging` = STG, `production` or none = no
strip). The config files hold only public endpoint and client identifiers. Staging and prod use the DEV public Google
clients until they have their own: an iOS Google client is bound to its bundle id, so Google sign-in in those flavors
needs their own clients first, and Sign in with Apple needs the capability on each bundle id. iOS 15 is the minimum.

Accounts are app_kit's (`vendor/app_kit_ui` 0.2.1, never edited in place): Google, Apple and email sign-in, the
Account screen (sign-in methods with "confirm it's you", phones signed in, Log out, Delete account with the 7-day grace
and the banner on Home) and the language (en, ro, fr, de, es, tr; the phone's language by default, chosen in the
drawer and sent to the server with `PUT /api/auth/me/locale`). The refresh token stays under
`split.auth.v2.<server>` and the installation id under `split.installation.id.v1`, so signed-in phones stay signed in.
