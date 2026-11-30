// Every word the package shows, in the six languages, in the order of [kitLanguages]: en, ro, fr, de, es, tr.
// {name} placeholders are filled by AppKitLocale.t. A small hand-written table on purpose: no code generation.

/// The languages the package (and the server side of app_kit) speak; English is the base.
const kitLanguages = ['en', 'ro', 'fr', 'de', 'es', 'tr'];

/// Each language in its own words, for the language screen.
const languageNames = {
  'en': 'English',
  'ro': 'Română',
  'fr': 'Français',
  'de': 'Deutsch',
  'es': 'Español',
  'tr': 'Türkçe',
};

const kitStrings = <String, List<String>>{
  // account screen
  'account': ['Account', 'Cont', 'Compte', 'Konto', 'Cuenta', 'Hesap'],
  'confirmed': ['confirmed', 'confirmat', 'confirmé', 'bestätigt', 'confirmado', 'onaylandı'],
  'not_confirmed': ['not confirmed', 'neconfirmat', 'non confirmé', 'nicht bestätigt', 'sin confirmar', 'onaylanmadı'],
  'sign_in_with': ['Sign in with', 'Conectare cu', 'Se connecter avec', 'Anmelden mit', 'Entrar con', 'Giriş yöntemleri'],
  'email_password': [
    'Email and password', 'Email și parolă', 'E-mail et mot de passe', 'E-Mail und Passwort', 'Correo y contraseña',
    'E-posta ve şifre'
  ],
  'added': [
    'Added {date}', 'Adăugat pe {date}', 'Ajouté le {date}', 'Hinzugefügt am {date}', 'Añadido el {date}',
    '{date} tarihinde eklendi'
  ],
  'last_used': [
    'last used {when}', 'folosit ultima dată {when}', 'dernière utilisation {when}', 'zuletzt genutzt {when}',
    'último uso {when}', 'son kullanım {when}'
  ],
  'not_added': ['Not added', 'Neadăugat', 'Non ajouté', 'Nicht hinzugefügt', 'Sin añadir', 'Eklenmedi'],
  'remove': ['Remove', 'Scoate', 'Retirer', 'Entfernen', 'Quitar', 'Kaldır'],
  'add': ['Add', 'Adaugă', 'Ajouter', 'Hinzufügen', 'Añadir', 'Ekle'],
  'only_way': [
    "{method} is your only way in, so it can't be removed. Add another first.",
    '{method} e singura ta cale de intrare, așa că nu poate fi scoasă. Adaugă întâi alta.',
    '{method} est votre seul moyen de connexion : impossible de le retirer. Ajoutez-en d’abord un autre.',
    '{method} ist dein einziger Zugang und kann nicht entfernt werden. Füge zuerst einen anderen hinzu.',
    '{method} es tu único acceso, así que no se puede quitar. Añade otro primero.',
    '{method} tek giriş yolun, bu yüzden kaldırılamaz. Önce başka bir yöntem ekle.'
  ],
  'keep_one': [
    'You keep at least one way to sign in.',
    'Păstrezi mereu cel puțin o cale de conectare.',
    'Vous gardez toujours au moins un moyen de connexion.',
    'Du behältst immer mindestens einen Zugang.',
    'Siempre conservas al menos una forma de entrar.',
    'En az bir giriş yolun her zaman kalır.'
  ],
  'phones': [
    'Phones signed in', 'Telefoane conectate', 'Téléphones connectés', 'Angemeldete Handys',
    'Móviles con sesión iniciada', 'Oturum açık telefonlar'
  ],
  'this_phone': ['this phone', 'telefonul ăsta', 'ce téléphone', 'dieses Handy', 'este móvil', 'bu telefon'],
  'sign_out': ['Sign out', 'Deconectează', 'Déconnecter', 'Abmelden', 'Cerrar sesión', 'Oturumu kapat'],
  'notifications': ['Notifications', 'Notificări', 'Notifications', 'Benachrichtigungen', 'Notificaciones', 'Bildirimler'],
  'language': ['Language', 'Limbă', 'Langue', 'Sprache', 'Idioma', 'Dil'],
  'like_phone_short': [
    'Like the phone · {language}', 'Ca telefonul · {language}', 'Comme le téléphone · {language}',
    'Wie das Handy · {language}', 'Como el móvil · {language}', 'Telefonla aynı · {language}'
  ],
  'log_out': ['Log out', 'Deconectează-te', 'Se déconnecter', 'Abmelden', 'Cerrar sesión', 'Çıkış yap'],
  'log_out_title': ['Log out?', 'Te deconectezi?', 'Se déconnecter ?', 'Abmelden?', '¿Cerrar sesión?', 'Çıkış yapılsın mı?'],
  'log_out_text': [
    'This phone stops getting your notifications until you sign in again.',
    'Telefonul ăsta nu mai primește notificările tale până te conectezi din nou.',
    'Ce téléphone ne reçoit plus vos notifications jusqu’à votre prochaine connexion.',
    'Dieses Handy bekommt deine Benachrichtigungen erst wieder, wenn du dich anmeldest.',
    'Este móvil deja de recibir tus notificaciones hasta que vuelvas a entrar.',
    'Bu telefon, yeniden giriş yapana kadar bildirimlerini almaz.'
  ],
  'delete_account': ['Delete account', 'Șterge contul', 'Supprimer le compte', 'Konto löschen', 'Eliminar cuenta', 'Hesabı sil'],
  'today': ['today', 'azi', 'aujourd’hui', 'heute', 'hoy', 'bugün'],
  'yesterday': ['yesterday', 'ieri', 'hier', 'gestern', 'ayer', 'dün'],
  'days_ago': ['{n} days ago', 'acum {n} zile', 'il y a {n} jours', 'vor {n} Tagen', 'hace {n} días', '{n} gün önce'],
  'never': ['never', 'niciodată', 'jamais', 'nie', 'nunca', 'hiç'],
  'load_failed': [
    'Could not load your account. Pull down to try again.',
    'Nu ți-am putut încărca contul. Trage în jos ca să reîncerci.',
    'Impossible de charger votre compte. Tirez vers le bas pour réessayer.',
    'Dein Konto konnte nicht geladen werden. Zum Neuladen nach unten ziehen.',
    'No se pudo cargar tu cuenta. Desliza hacia abajo para reintentarlo.',
    'Hesabın yüklenemedi. Yeniden denemek için aşağı çek.'
  ],
  'added_msg': ['{method} added.', '{method} a fost adăugat.', '{method} ajouté.', '{method} hinzugefügt.', '{method} añadido.', '{method} eklendi.'],
  'removed_msg': ['{method} removed.', '{method} a fost scos.', '{method} retiré.', '{method} entfernt.', '{method} quitado.', '{method} kaldırıldı.'],
  'signed_out_msg': [
    '{device} is signed out.', '{device} a fost deconectat.', '{device} est déconnecté.', '{device} ist abgemeldet.',
    'Se cerró la sesión en {device}.', '{device} oturumu kapatıldı.'
  ],
  'email_sent': [
    'Check your email and open the link to finish adding it.',
    'Verifică emailul și deschide linkul ca să termini.',
    'Consultez vos e-mails et ouvrez le lien pour terminer.',
    'Prüfe deine E-Mails und öffne den Link, um es abzuschließen.',
    'Revisa tu correo y abre el enlace para terminar.',
    'E-postanı kontrol et ve bitirmek için bağlantıyı aç.'
  ],
  'add_email_title': [
    'Add email and password', 'Adaugă email și parolă', 'Ajouter un e-mail et un mot de passe',
    'E-Mail und Passwort hinzufügen', 'Añadir correo y contraseña', 'E-posta ve şifre ekle'
  ],
  'email': ['Email', 'Email', 'E-mail', 'E-Mail', 'Correo', 'E-posta'],
  'new_password': [
    'New password (12–128 characters)', 'Parolă nouă (12–128 caractere)', 'Nouveau mot de passe (12 à 128 caractères)',
    'Neues Passwort (12–128 Zeichen)', 'Contraseña nueva (12–128 caracteres)', 'Yeni şifre (12–128 karakter)'
  ],
  'send_link': ['Send the link', 'Trimite linkul', 'Envoyer le lien', 'Link senden', 'Enviar el enlace', 'Bağlantıyı gönder'],
  // confirm it's you
  'confirm_title': [
    "Confirm it's you", 'Confirmă că ești tu', 'Confirmez que c’est vous', 'Bestätige, dass du es bist',
    'Confirma que eres tú', 'Sen olduğunu onayla'
  ],
  'confirm_password_text': [
    'Enter your password to continue.', 'Scrie parola ca să continui.', 'Saisissez votre mot de passe pour continuer.',
    'Gib dein Passwort ein, um fortzufahren.', 'Escribe tu contraseña para continuar.', 'Devam etmek için şifreni gir.'
  ],
  'confirm_provider_text': [
    'Sign in again with {method} to continue.', 'Conectează-te din nou cu {method} ca să continui.',
    'Reconnectez-vous avec {method} pour continuer.', 'Melde dich erneut mit {method} an, um fortzufahren.',
    'Vuelve a entrar con {method} para continuar.', 'Devam etmek için {method} ile yeniden giriş yap.'
  ],
  'password': ['Password', 'Parolă', 'Mot de passe', 'Passwort', 'Contraseña', 'Şifre'],
  'confirm': ['Confirm', 'Confirmă', 'Confirmer', 'Bestätigen', 'Confirmar', 'Onayla'],
  'continue_with': [
    'Continue with {method}', 'Continuă cu {method}', 'Continuer avec {method}', 'Weiter mit {method}',
    'Continuar con {method}', '{method} ile devam et'
  ],
  'cancel': ['Cancel', 'Anulează', 'Annuler', 'Abbrechen', 'Cancelar', 'Vazgeç'],
  'show_password': ['Show password', 'Arată parola', 'Afficher le mot de passe', 'Passwort zeigen', 'Mostrar contraseña', 'Şifreyi göster'],
  // delete account
  'delete_intro': [
    'Your account is deleted 7 days after you confirm. Until then you can sign in and cancel.',
    'Contul tău e șters la 7 zile după ce confirmi. Până atunci te poți conecta și poți anula.',
    'Votre compte est supprimé 7 jours après votre confirmation. D’ici là, vous pouvez vous connecter et annuler.',
    'Dein Konto wird 7 Tage nach deiner Bestätigung gelöscht. Bis dahin kannst du dich anmelden und abbrechen.',
    'Tu cuenta se elimina 7 días después de que confirmes. Hasta entonces puedes entrar y cancelarlo.',
    'Hesabın, onayladıktan 7 gün sonra silinir. O zamana kadar giriş yapıp iptal edebilirsin.'
  ],
  'what_deleted': ['What is deleted', 'Ce se șterge', 'Ce qui est supprimé', 'Was gelöscht wird', 'Qué se elimina', 'Neler silinir'],
  'what_stays': ['What stays', 'Ce rămâne', 'Ce qui reste', 'Was bleibt', 'Qué se queda', 'Neler kalır'],
  'delete_my_account': [
    'Delete my account', 'Șterge-mi contul', 'Supprimer mon compte', 'Mein Konto löschen', 'Eliminar mi cuenta', 'Hesabımı sil'
  ],
  // the banner on the app's home
  'deleted_on': [
    'Your account will be deleted on {date}', 'Contul tău va fi șters pe {date}', 'Votre compte sera supprimé le {date}',
    'Dein Konto wird am {date} gelöscht', 'Tu cuenta se eliminará el {date}', 'Hesabın {date} tarihinde silinecek'
  ],
  'changed_mind': [
    'Changed your mind? Nothing is lost yet.', 'Te-ai răzgândit? Nu s-a pierdut nimic încă.',
    'Vous avez changé d’avis ? Rien n’est encore perdu.', 'Umentschieden? Noch ist nichts verloren.',
    '¿Has cambiado de idea? Aún no se ha perdido nada.', 'Fikrini mi değiştirdin? Henüz hiçbir şey kaybolmadı.'
  ],
  'cancel_deletion': [
    'Cancel deletion', 'Anulează ștergerea', 'Annuler la suppression', 'Löschung abbrechen', 'Cancelar la eliminación',
    'Silmeyi iptal et'
  ],
  'deletion_cancelled': ['Your account stays.', 'Contul tău rămâne.', 'Votre compte est conservé.', 'Dein Konto bleibt.', 'Tu cuenta se queda.', 'Hesabın kalıyor.'],
  // language screen
  'like_phone': ['Like the phone', 'Ca telefonul', 'Comme le téléphone', 'Wie das Handy', 'Como el móvil', 'Telefonla aynı'],
  'now': ['Now: {language}', 'Acum: {language}', 'Actuellement : {language}', 'Jetzt: {language}', 'Ahora: {language}', 'Şu an: {language}'],
  'language_note': [
    'The app, its notifications and its emails come in this language.',
    'Aplicația, notificările și emailurile ei vin în limba asta.',
    'L’app, ses notifications et ses e-mails sont dans cette langue.',
    'Die App, ihre Benachrichtigungen und E-Mails kommen in dieser Sprache.',
    'La app, sus notificaciones y sus correos llegan en este idioma.',
    'Uygulama, bildirimleri ve e-postaları bu dilde gelir.'
  ],
  // sign-in screen
  'welcome_back': ['Welcome back', 'Bine ai revenit', 'Bon retour', 'Willkommen zurück', 'Hola de nuevo', 'Tekrar hoş geldin'],
  'create_your_account': ['Create your account', 'Creează-ți contul', 'Créez votre compte', 'Erstelle dein Konto', 'Crea tu cuenta', 'Hesabını oluştur'],
  'or_email': ['or use your email', 'sau folosește emailul', 'ou utilisez votre e-mail', 'oder nutze deine E-Mail', 'o usa tu correo', 'ya da e-postanı kullan'],
  'name': ['Name', 'Nume', 'Nom', 'Name', 'Nombre', 'Ad'],
  'sign_in': ['Sign in', 'Conectează-te', 'Se connecter', 'Anmelden', 'Entrar', 'Giriş yap'],
  'create_account': ['Create account', 'Creează cont', 'Créer un compte', 'Konto erstellen', 'Crear cuenta', 'Hesap oluştur'],
  'have_account': [
    'Already have an account? Sign in', 'Ai deja cont? Conectează-te', 'Déjà un compte ? Connectez-vous',
    'Schon ein Konto? Anmelden', '¿Ya tienes cuenta? Entra', 'Hesabın var mı? Giriş yap'
  ],
  'new_account': ['Create an account', 'Creează un cont', 'Créer un compte', 'Ein Konto erstellen', 'Crear una cuenta', 'Hesap oluştur'],
  'forgot_password': ['Forgot password?', 'Ai uitat parola?', 'Mot de passe oublié ?', 'Passwort vergessen?', '¿Olvidaste la contraseña?', 'Şifreni mi unuttun?'],
  'resend': [
    'Resend confirmation email', 'Retrimite emailul de confirmare', 'Renvoyer l’e-mail de confirmation',
    'Bestätigungs-E-Mail erneut senden', 'Reenviar el correo de confirmación', 'Onay e-postasını yeniden gönder'
  ],
  'check_email': [
    'If this address can be used, check your email to continue.',
    'Dacă adresa poate fi folosită, verifică emailul ca să continui.',
    'Si cette adresse peut être utilisée, consultez vos e-mails pour continuer.',
    'Wenn diese Adresse genutzt werden kann, prüfe deine E-Mails, um fortzufahren.',
    'Si esta dirección se puede usar, revisa tu correo para continuar.',
    'Bu adres kullanılabiliyorsa devam etmek için e-postanı kontrol et.'
  ],
  // what the server answers, said to the person
  'error.invalid_credentials': [
    'Incorrect email or password.', 'Email sau parolă greșită.', 'E-mail ou mot de passe incorrect.',
    'E-Mail oder Passwort falsch.', 'Correo o contraseña incorrectos.', 'E-posta veya şifre yanlış.'
  ],
  'error.too_many_attempts': [
    'Too many attempts. Try again later.', 'Prea multe încercări. Încearcă mai târziu.',
    'Trop de tentatives. Réessayez plus tard.', 'Zu viele Versuche. Versuche es später erneut.',
    'Demasiados intentos. Inténtalo más tarde.', 'Çok fazla deneme. Daha sonra tekrar dene.'
  ],
  'error.reauthentication_required': [
    "Confirm it's you with a sign-in method of this account.",
    'Confirmă că ești tu cu o metodă de conectare a acestui cont.',
    'Confirmez que c’est vous avec une méthode de connexion de ce compte.',
    'Bestätige mit einer Anmeldemethode dieses Kontos, dass du es bist.',
    'Confirma que eres tú con un método de acceso de esta cuenta.',
    'Bu hesabın bir giriş yöntemiyle sen olduğunu onayla.'
  ],
  'error.identity_already_linked': [
    'This sign-in already belongs to another account.', 'Această conectare aparține deja altui cont.',
    'Cette connexion appartient déjà à un autre compte.', 'Diese Anmeldung gehört schon zu einem anderen Konto.',
    'Este acceso ya pertenece a otra cuenta.', 'Bu giriş zaten başka bir hesaba ait.'
  ],
  'error.password_already_exists': [
    'This account already has email and password.', 'Contul are deja email și parolă.',
    'Ce compte a déjà un e-mail et un mot de passe.', 'Dieses Konto hat schon E-Mail und Passwort.',
    'Esta cuenta ya tiene correo y contraseña.', 'Bu hesapta zaten e-posta ve şifre var.'
  ],
  'error.last_sign_in_method': [
    'You keep at least one way to sign in.', 'Păstrezi mereu cel puțin o cale de conectare.',
    'Vous gardez toujours au moins un moyen de connexion.', 'Du behältst immer mindestens einen Zugang.',
    'Siempre conservas al menos una forma de entrar.', 'En az bir giriş yolun her zaman kalır.'
  ],
  'error.invalid_provider_token': [
    'The sign-in could not be checked. Try again.', 'Conectarea nu a putut fi verificată. Încearcă din nou.',
    'La connexion n’a pas pu être vérifiée. Réessayez.', 'Die Anmeldung konnte nicht geprüft werden. Versuche es erneut.',
    'No se pudo comprobar el acceso. Inténtalo de nuevo.', 'Giriş doğrulanamadı. Tekrar dene.'
  ],
  'error.password_length_12_128': [
    'Use a password of 12 to 128 characters.', 'Folosește o parolă de 12–128 de caractere.',
    'Choisissez un mot de passe de 12 à 128 caractères.', 'Nutze ein Passwort mit 12 bis 128 Zeichen.',
    'Usa una contraseña de 12 a 128 caracteres.', '12–128 karakterlik bir şifre kullan.'
  ],
  'error.invalid_email': [
    'Enter a valid email address.', 'Scrie o adresă de email validă.', 'Saisissez une adresse e-mail valide.',
    'Gib eine gültige E-Mail-Adresse ein.', 'Escribe un correo válido.', 'Geçerli bir e-posta adresi gir.'
  ],
  'error.email_not_verified': [
    'Confirm your email before signing in.', 'Confirmă-ți emailul înainte să te conectezi.',
    'Confirmez votre e-mail avant de vous connecter.', 'Bestätige deine E-Mail, bevor du dich anmeldest.',
    'Confirma tu correo antes de entrar.', 'Giriş yapmadan önce e-postanı onayla.'
  ],
  'error.generic': [
    'Something went wrong. Try again.', 'Ceva n-a mers. Încearcă din nou.', 'Un problème est survenu. Réessayez.',
    'Etwas ist schiefgelaufen. Versuche es erneut.', 'Algo salió mal. Inténtalo de nuevo.', 'Bir şeyler ters gitti. Tekrar dene.'
  ],
};

/// Short month names for dates such as "3 Nov 2026".
const kitMonths = <String, List<String>>{
  'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  'ro': ['ian.', 'feb.', 'mar.', 'apr.', 'mai', 'iun.', 'iul.', 'aug.', 'sept.', 'oct.', 'nov.', 'dec.'],
  'fr': ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'],
  'de': ['Jan.', 'Feb.', 'März', 'Apr.', 'Mai', 'Juni', 'Juli', 'Aug.', 'Sept.', 'Okt.', 'Nov.', 'Dez.'],
  'es': ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic'],
  'tr': ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'],
};
