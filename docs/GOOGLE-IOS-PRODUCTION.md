# Google Sign-In — iOS production configuration

Scope: Flutter iOS `prod` only. Backend, DEV/staging configuration and Android
production credentials are unchanged. No backend deployment is needed by this change.

- Bundle ID: `com.dddcreate.split`
- Google Server/Web client ID: `878263733237-1jtodjb761vcnggq2343bibdc7vvlv2k.apps.googleusercontent.com`
- Google iOS client ID: `878263733237-evmp9c2g0l394cm38qj0b6tji90t8cfd.apps.googleusercontent.com`
- iOS callback scheme: `com.googleusercontent.apps.878263733237-evmp9c2g0l394cm38qj0b6tji90t8cfd`

These are public client identifiers, not client secrets. The mobile app performs
native Google sign-in and posts the returned ID token to `/api/auth/google`.
The Server/Web ID is passed as `serverClientId`, so the backend must accept it as
the audience. It is not the iOS or Android OAuth client ID. No server auth code or
Google client secret is sent by the mobile app.

## Build configuration

Dart definitions: `apps/mobile/config/production.ios.json`.
Native iOS values: `apps/mobile/ios/Flutter/GoogleProduction.xcconfig`, included only by
Debug-prod, Profile-prod and Release-prod. Existing DEV/staging includes are intact.
Use the production definition file together with the production flavor; selecting
only a release build does not select these Dart definitions.

`SPLIT_API_BASE_URL` must be the confirmed public production backend URL. It is currently
empty pending confirmation from Windows; no DEV or guessed URL is substituted.
The current unsigned build validates compilation and OAuth configuration only;
it is not ready for a live production sign-in until this URL is configured and
rebuilt. `APP_AUTH_V2=true` selects the existing first-party identity flow.

From `apps/mobile`:

```sh
flutter analyze --no-pub
flutter test --no-pub
flutter build ios --release --flavor prod --no-codesign --no-pub \
  --dart-define-from-file=config/production.ios.json
```

The output is an unsigned device app, not a published release or installable signed
IPA. A later authorized distribution build needs the Apple signing profile for the
production bundle. No certificates/profiles are stored in Git.

## Validation

The Google production test checks that the native callback and Dart IDs agree and
are distinct from DEV. A mocked native channel checks the actual Google SDK init
parameters and verifies that only the ID token and device metadata reach the
backend request. No real Google login, account creation or backend write is tested.
Inspect the built Info.plist to verify CFBundleIdentifier, GIDClientID and the
reversed callback. The Web client ID is supplied by Dart to GoogleSignIn.

Android production remains pending its release/Google Play signing certificate
SHA-1 and OAuth client setup. Do not use this iOS configuration for Android and do
not reuse a debug signing SHA-1. No push, backend deploy or migrations are performed
as part of this local change.
