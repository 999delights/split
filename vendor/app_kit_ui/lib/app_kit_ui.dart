/// The account screens of app_kit for the apps: sign-in methods, phones, language, account deletion, and the
/// client of the app's /api/auth. Each app passes its own palette and callbacks; nothing here belongs to one app.
library;

export 'src/account_avatar.dart' show AccountAvatarButton;
export 'src/account_screen.dart' show AccountScreen;
export 'src/app_auth.dart' show AppAuth, AppAuthFailure, AppleTokenSheet, GoogleTokenSheet;
export 'src/app_message.dart' show AppMessenger, showAppMessage;
export 'src/confirm_sheet.dart' show ConfirmSheet, confirmItsYou;
export 'src/delete_account_screen.dart' show DeleteAccountScreen;
export 'src/deletion_banner.dart' show DeletionBanner;
export 'src/device_identity.dart' show DeviceIdentity;
export 'src/kit.dart' show AppKit;
export 'src/language_screen.dart' show LanguageScreen;
export 'src/locale.dart' show AppKitLocale;
export 'src/palette.dart' show AppKitPalette, AppKitTheme;
export 'src/sign_in_screen.dart' show SignInScreen;
export 'src/store.dart' show AppKitStore, MemoryStore, SecureStore;
export 'src/strings.dart' show kitLanguages, languageNames;
