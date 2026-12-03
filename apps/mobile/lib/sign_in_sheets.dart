import 'dart:convert';

import 'package:app_kit_ui/app_kit_ui.dart';
import 'package:crypto/crypto.dart';
import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';
import 'package:sign_in_with_apple/sign_in_with_apple.dart';

// Google's and Apple's own sheets, which app_kit's AppAuth asks for an identity token (GoogleTokenSheet,
// AppleTokenSheet). The client ids come from the build's configuration (config/<environment>.json). A sheet that
// is not configured for this build answers AppAuthFailure(0, '<provider>_not_configured'): the screens say it in the
// person's language.

/// An identity token from Google. [fresh] signs out of Google in the app first, so the sheet asks which account and
/// the token is new (a re-authentication must be at most 10 minutes old). Null when the person closed the sheet.
Future<String?> googleSheet({bool fresh = false}) async {
  const serverId = String.fromEnvironment('AUTH_GOOGLE_SERVER_CLIENT_ID');
  const iosId = String.fromEnvironment('AUTH_GOOGLE_IOS_CLIENT_ID');
  if (serverId.isEmpty) throw const AppAuthFailure(0, 'google_not_configured');
  final google = GoogleSignIn(
      serverClientId: serverId,
      clientId: !kIsWeb && defaultTargetPlatform == TargetPlatform.iOS && iosId.isNotEmpty ? iosId : null);
  if (fresh) await google.signOut();
  final account = await google.signIn();
  if (account == null) return null;
  final credential = await account.authentication;
  if (credential.idToken == null) throw const AppAuthFailure(0, 'invalid_provider_token');
  return credential.idToken;
}

/// An identity token from Apple bound to the server's [nonce]; null when the person closed the sheet.
Future<String?> appleSheet(String nonce) async {
  const serviceId = String.fromEnvironment('AUTH_APPLE_SERVICE_ID');
  const redirect = String.fromEnvironment('AUTH_APPLE_REDIRECT_URL');
  final webFlow = kIsWeb || defaultTargetPlatform == TargetPlatform.android;
  if (webFlow && (serviceId.isEmpty || !redirect.startsWith('https://'))) {
    throw const AppAuthFailure(0, 'apple_not_configured');
  }
  final AuthorizationCredentialAppleID result;
  try {
    result = await SignInWithApple.getAppleIDCredential(
        webAuthenticationOptions:
            webFlow ? WebAuthenticationOptions(clientId: serviceId, redirectUri: Uri.parse(redirect)) : null,
        scopes: [AppleIDAuthorizationScopes.email, AppleIDAuthorizationScopes.fullName],
        nonce: sha256.convert(utf8.encode(nonce)).toString());
  } on SignInWithAppleAuthorizationException catch (e) {
    if (e.code == AuthorizationErrorCode.canceled) return null;
    rethrow;
  }
  if (result.identityToken == null) throw const AppAuthFailure(0, 'invalid_provider_token');
  return result.identityToken;
}
