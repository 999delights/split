// What a build of Split knows about its environment: config/<environment>.json, passed with
// --dart-define-from-file (FLAVORS.md). Public identifiers only; provider secrets live on the server.

/// The Split server (the groups API under /api/v1 and the account under /api/auth).
const apiBase = String.fromEnvironment('SPLIT_API_BASE_URL', defaultValue: 'http://127.0.0.1:3400');

/// Which environment this build talks to: APP_ENV of `config/<environment>.json` ('development', 'staging',
/// 'production'). Empty in a build without one, which then behaves as production (no environment strip).
const splitEnvironment = String.fromEnvironment('APP_ENV');

/// Split accounts (app_kit identity on the server). Off: the local v0 preview with SPLIT_DEV_TOKEN.
const useApplicationIdentity = bool.fromEnvironment('APP_AUTH_V2');

/// The local v0 preview's token (never in a real build).
const devToken = String.fromEnvironment('SPLIT_DEV_TOKEN');
