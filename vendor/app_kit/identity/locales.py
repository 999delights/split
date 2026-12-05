"""The kit's own words in the six languages: account emails, buttons, the email footer and the notification email.

English lives with the templates (templates.CORE) and is the base every other language falls back to. Each entry
here is (subject, body, label, note) with the same {{placeholders}} as the English copy.
"""
from ..config import LANGUAGES

# template -> locale -> (subject, body, status label, closing note)
CORE_TEXTS = {
    'welcome': {
        'ro': ('Bun venit în {{app_name}}',
               'Salut {{display_name}},\n\nContul tău {{app_name}} e gata.\n\nDeschide aplicația ca să începi.',
               'BUN VENIT',
               'Păstrează-ți datele de conectare doar pentru tine. Metodele de conectare le vezi în aplicație.'),
        'fr': ('Bienvenue sur {{app_name}}',
               'Bonjour {{display_name}},\n\nVotre compte {{app_name}} est prêt.\n\nOuvrez l’app pour commencer.',
               'BIENVENUE',
               'Gardez vos identifiants pour vous. Vous pouvez voir vos méthodes de connexion dans l’app.'),
        'de': ('Willkommen bei {{app_name}}',
               'Hallo {{display_name}},\n\ndein {{app_name}}-Konto ist bereit.\n\nÖffne die App, um loszulegen.',
               'WILLKOMMEN',
               'Behalte deine Anmeldedaten für dich. Deine Anmeldemethoden siehst du in der App.'),
        'es': ('Te damos la bienvenida a {{app_name}}',
               'Hola, {{display_name}}:\n\nTu cuenta de {{app_name}} está lista.\n\nAbre la app para empezar.',
               'BIENVENIDA',
               'No compartas tus datos de acceso. Puedes revisar tus métodos de acceso en la app.'),
        'tr': ('{{app_name}} uygulamasına hoş geldin',
               'Merhaba {{display_name}},\n\n{{app_name}} hesabın hazır.\n\nBaşlamak için uygulamayı aç.',
               'HOŞ GELDİN',
               'Giriş bilgilerini kimseyle paylaşma. Bağlı giriş yöntemlerini uygulamada görebilirsin.'),
    },
    'email-verification': {
        'ro': ('Confirmă adresa de email pentru {{app_name}}',
               'Salut {{display_name}},\n\nConfirmă adresa asta ca să te poți conecta cu email în {{app_name}}.',
               'CONFIRMĂ EMAILUL',
               'Linkul expiră în 24 de ore și merge o singură dată. Dacă nu l-ai cerut tu, ignoră acest email.'),
        'fr': ('Confirmez votre e-mail pour {{app_name}}',
               'Bonjour {{display_name}},\n\nConfirmez cette adresse pour vous connecter à {{app_name}} par e-mail.',
               'CONFIRMEZ VOTRE E-MAIL',
               'Ce lien expire dans 24 heures et ne sert qu’une fois. Si vous ne l’avez pas demandé, ignorez cet e-mail.'),
        'de': ('Bestätige deine E-Mail für {{app_name}}',
               'Hallo {{display_name}},\n\nbestätige diese Adresse, um dich bei {{app_name}} mit E-Mail anzumelden.',
               'E-MAIL BESTÄTIGEN',
               'Der Link ist 24 Stunden gültig und funktioniert nur einmal. Wenn du ihn nicht angefordert hast, '
               'ignoriere diese E-Mail.'),
        'es': ('Confirma tu correo para {{app_name}}',
               'Hola, {{display_name}}:\n\nConfirma esta dirección para entrar en {{app_name}} con tu correo.',
               'CONFIRMA TU CORREO',
               'El enlace caduca en 24 horas y solo sirve una vez. Si no lo pediste, ignora este correo.'),
        'tr': ('{{app_name}} için e-postanı onayla',
               'Merhaba {{display_name}},\n\n{{app_name}} uygulamasına e-postayla girebilmek için bu adresi onayla.',
               'E-POSTANI ONAYLA',
               'Bu bağlantı 24 saat geçerli ve yalnızca bir kez kullanılabilir. Sen istemediysen bu e-postayı yok say.'),
    },
    'password-reset': {
        'ro': ('Resetează parola {{app_name}}',
               'Salut {{display_name}},\n\nAi cerut să-ți resetezi parola {{app_name}}. Alege una nouă cu linkul '
               'securizat de mai jos.',
               'RESETEAZĂ PAROLA',
               'Linkul expiră într-o oră și merge o singură dată. Dacă nu l-ai cerut tu, parola nu s-a schimbat; '
               'ignoră acest email.'),
        'fr': ('Réinitialisez votre mot de passe {{app_name}}',
               'Bonjour {{display_name}},\n\nVous avez demandé à réinitialiser votre mot de passe {{app_name}}. '
               'Choisissez-en un nouveau avec le lien sécurisé ci-dessous.',
               'NOUVEAU MOT DE PASSE',
               'Ce lien expire dans une heure et ne sert qu’une fois. Si vous ne l’avez pas demandé, votre mot de passe '
               'n’a pas changé ; ignorez cet e-mail.'),
        'de': ('Setze dein {{app_name}}-Passwort zurück',
               'Hallo {{display_name}},\n\ndu möchtest dein {{app_name}}-Passwort zurücksetzen. Wähle mit dem sicheren '
               'Link unten ein neues.',
               'PASSWORT ZURÜCKSETZEN',
               'Der Link ist eine Stunde gültig und funktioniert nur einmal. Wenn du ihn nicht angefordert hast, bleibt '
               'dein Passwort unverändert; ignoriere diese E-Mail.'),
        'es': ('Restablece tu contraseña de {{app_name}}',
               'Hola, {{display_name}}:\n\nPediste restablecer tu contraseña de {{app_name}}. Elige una nueva con el '
               'enlace seguro de abajo.',
               'RESTABLECE TU CONTRASEÑA',
               'El enlace caduca en una hora y solo sirve una vez. Si no lo pediste, tu contraseña no ha cambiado; '
               'ignora este correo.'),
        'tr': ('{{app_name}} şifreni sıfırla',
               'Merhaba {{display_name}},\n\n{{app_name}} şifreni sıfırlamak istedin. Aşağıdaki güvenli bağlantıyla '
               'yeni bir şifre seç.',
               'ŞİFRENİ SIFIRLA',
               'Bu bağlantı bir saat geçerli ve yalnızca bir kez kullanılabilir. Sen istemediysen şifren değişmedi; '
               'bu e-postayı yok say.'),
    },
    'password-changed': {
        'ro': ('Parola {{app_name}} a fost schimbată',
               'Salut {{display_name}},\n\nParola ta {{app_name}} a fost schimbată și celelalte sesiuni au fost '
               'deconectate.',
               'PAROLĂ SCHIMBATĂ',
               'Dacă nu ai făcut tu schimbarea, cere o resetare a parolei din aplicație și contactează-ne.'),
        'fr': ('Votre mot de passe {{app_name}} a été modifié',
               'Bonjour {{display_name}},\n\nVotre mot de passe {{app_name}} a été modifié et vos autres sessions ont '
               'été déconnectées.',
               'MOT DE PASSE MODIFIÉ',
               'Si vous n’êtes pas à l’origine de ce changement, demandez une réinitialisation depuis l’app et '
               'contactez le support.'),
        'de': ('Dein {{app_name}}-Passwort wurde geändert',
               'Hallo {{display_name}},\n\ndein {{app_name}}-Passwort wurde geändert und deine anderen Sitzungen '
               'wurden abgemeldet.',
               'PASSWORT GEÄNDERT',
               'Wenn du das nicht warst, setze dein Passwort in der App zurück und kontaktiere den Support.'),
        'es': ('Se cambió tu contraseña de {{app_name}}',
               'Hola, {{display_name}}:\n\nTu contraseña de {{app_name}} se ha cambiado y se han cerrado tus otras '
               'sesiones.',
               'CONTRASEÑA CAMBIADA',
               'Si no hiciste este cambio, restablece la contraseña desde la app y contacta con soporte.'),
        'tr': ('{{app_name}} şifren değiştirildi',
               'Merhaba {{display_name}},\n\n{{app_name}} şifren güncellendi ve diğer oturumların kapatıldı.',
               'ŞİFRE GÜNCELLENDİ',
               'Bu değişikliği sen yapmadıysan uygulamadan şifre sıfırlama iste ve destekle iletişime geç.'),
    },
    'identity-linked': {
        'ro': ('Metodă de conectare adăugată la {{app_name}}: {{provider}}',
               'Salut {{display_name}},\n\nDe acum te poți conecta la contul {{app_name}} și cu {{provider}}.',
               'METODĂ DE CONECTARE ADĂUGATĂ',
               'Dacă nu ai adăugat-o tu, deschide direct aplicația și contactează-ne. Nu da nimănui datele de conectare.'),
        'fr': ('Nouvelle méthode de connexion pour {{app_name}} : {{provider}}',
               'Bonjour {{display_name}},\n\n{{provider}} est maintenant lié à votre compte {{app_name}}.',
               'MÉTHODE DE CONNEXION AJOUTÉE',
               'Si vous n’avez pas ajouté cette méthode, ouvrez l’app directement et contactez le support. Ne partagez '
               'jamais vos identifiants.'),
        'de': ('{{provider}} zu deiner {{app_name}}-Anmeldung hinzugefügt',
               'Hallo {{display_name}},\n\n{{provider}} ist jetzt mit deinem {{app_name}}-Konto verbunden.',
               'ANMELDEMETHODE VERBUNDEN',
               'Wenn du das nicht warst, öffne direkt die App und kontaktiere den Support. Gib deine Anmeldedaten nie '
               'weiter.'),
        'es': ('Nuevo método de acceso a {{app_name}}: {{provider}}',
               'Hola, {{display_name}}:\n\n{{provider}} ya está vinculado a tu cuenta de {{app_name}}.',
               'MÉTODO DE ACCESO AÑADIDO',
               'Si no añadiste este método, abre la app directamente y contacta con soporte. Nunca compartas tus datos '
               'de acceso.'),
        'tr': ('{{provider}}, {{app_name}} girişine eklendi',
               'Merhaba {{display_name}},\n\n{{provider}} artık {{app_name}} hesabına bağlı.',
               'GİRİŞ YÖNTEMİ EKLENDİ',
               'Bu yöntemi sen eklemediysen uygulamayı doğrudan aç ve destekle iletişime geç. Giriş bilgilerini asla '
               'paylaşma.'),
    },
    'security-alert': {
        'ro': ('Verifică accesul la contul {{app_name}}',
               'Salut {{display_name}},\n\nAi o schimbare de securitate de verificat în {{app_name}}. Deschide '
               'aplicația și verifică metodele de conectare și dispozitivele.',
               'SECURITATEA CONTULUI',
               'Deschide direct aplicația ca să-ți verifici contul. Contactează-ne dacă nu recunoști o schimbare.'),
        'fr': ('Vérifiez l’accès à votre compte {{app_name}}',
               'Bonjour {{display_name}},\n\nUne mise à jour de sécurité est à vérifier dans {{app_name}}. Ouvrez l’app '
               'et vérifiez vos méthodes de connexion et vos appareils.',
               'SÉCURITÉ DU COMPTE',
               'Ouvrez l’app directement pour vérifier votre compte. Contactez le support si vous ne reconnaissez pas un '
               'changement.'),
        'de': ('Prüfe den Zugang zu deinem {{app_name}}-Konto',
               'Hallo {{display_name}},\n\nin {{app_name}} gibt es eine Sicherheitsänderung zu prüfen. Öffne die App und '
               'prüfe deine Anmeldemethoden und Geräte.',
               'KONTOSICHERHEIT',
               'Öffne direkt die App, um dein Konto zu prüfen. Kontaktiere den Support, wenn du eine Änderung nicht '
               'kennst.'),
        'es': ('Revisa el acceso a tu cuenta de {{app_name}}',
               'Hola, {{display_name}}:\n\nHay un cambio de seguridad que revisar en {{app_name}}. Abre la app y revisa '
               'tus métodos de acceso y dispositivos.',
               'SEGURIDAD DE LA CUENTA',
               'Abre la app directamente para revisar tu cuenta. Contacta con soporte si no reconoces algún cambio.'),
        'tr': ('{{app_name}} hesap erişimini kontrol et',
               'Merhaba {{display_name}},\n\n{{app_name}} uygulamasında incelemen gereken bir güvenlik değişikliği var. '
               'Uygulamayı aç, giriş yöntemlerini ve cihazlarını kontrol et.',
               'HESAP GÜVENLİĞİ',
               'Hesabını incelemek için uygulamayı doğrudan aç. Tanımadığın bir değişiklik varsa destekle iletişime geç.'),
    },
    'new-device': {
        'ro': ('Conectare nouă în {{app_name}}',
               'Salut {{display_name}},\n\nContul tău {{app_name}} tocmai a fost folosit pe un dispozitiv nou: '
               '{{device_name}} ({{device_platform}}).\n\nDacă ai fost tu, nu e nimic de făcut.',
               'DISPOZITIV NOU',
               'Dacă nu ai fost tu, deschide aplicația, deconectează acel dispozitiv și schimbă-ți parola.'),
        'fr': ('Nouvelle connexion à {{app_name}}',
               'Bonjour {{display_name}},\n\nVotre compte {{app_name}} vient d’être connecté sur un nouvel appareil : '
               '{{device_name}} ({{device_platform}}).\n\nSi c’était vous, il n’y a rien à faire.',
               'NOUVEL APPAREIL',
               'Si ce n’était pas vous, ouvrez l’app, déconnectez cet appareil et changez votre mot de passe.'),
        'de': ('Neue Anmeldung bei {{app_name}}',
               'Hallo {{display_name}},\n\ndein {{app_name}}-Konto wurde gerade auf einem neuen Gerät angemeldet: '
               '{{device_name}} ({{device_platform}}).\n\nWenn du das warst, musst du nichts tun.',
               'NEUES GERÄT',
               'Wenn du das nicht warst, öffne die App, melde das Gerät ab und ändere dein Passwort.'),
        'es': ('Nuevo acceso a {{app_name}}',
               'Hola, {{display_name}}:\n\nAcaban de entrar en tu cuenta de {{app_name}} desde un dispositivo nuevo: '
               '{{device_name}} ({{device_platform}}).\n\nSi fuiste tú, no tienes que hacer nada.',
               'DISPOSITIVO NUEVO',
               'Si no fuiste tú, abre la app, cierra la sesión de ese dispositivo y cambia tu contraseña.'),
        'tr': ('{{app_name}} hesabına yeni giriş',
               'Merhaba {{display_name}},\n\n{{app_name}} hesabına yeni bir cihazdan giriş yapıldı: {{device_name}} '
               '({{device_platform}}).\n\nBu sensen yapman gereken bir şey yok.',
               'YENİ CİHAZ',
               'Bu sen değilsen uygulamayı aç, o cihazın oturumunu kapat ve şifreni değiştir.'),
    },
    'method-removed': {
        'ro': ('Metodă de conectare eliminată din {{app_name}}: {{provider}}',
               'Salut {{display_name}},\n\nNu te mai poți conecta la contul {{app_name}} cu {{provider}}.',
               'METODĂ DE CONECTARE SCOASĂ',
               'Dacă nu ai scos-o tu, deschide aplicația, verifică dispozitivele și contactează-ne.'),
        'fr': ('Méthode de connexion retirée de {{app_name}} : {{provider}}',
               'Bonjour {{display_name}},\n\n{{provider}} ne permet plus de vous connecter à votre compte {{app_name}}.',
               'MÉTHODE DE CONNEXION RETIRÉE',
               'Si vous ne l’avez pas retirée, ouvrez l’app, vérifiez vos appareils et contactez le support.'),
        'de': ('{{provider}} aus deiner {{app_name}}-Anmeldung entfernt',
               'Hallo {{display_name}},\n\nmit {{provider}} kannst du dich nicht mehr bei deinem {{app_name}}-Konto '
               'anmelden.',
               'ANMELDEMETHODE ENTFERNT',
               'Wenn du das nicht warst, öffne die App, prüfe deine Geräte und kontaktiere den Support.'),
        'es': ('Método de acceso quitado de {{app_name}}: {{provider}}',
               'Hola, {{display_name}}:\n\nYa no puedes usar {{provider}} para entrar en tu cuenta de {{app_name}}.',
               'MÉTODO DE ACCESO QUITADO',
               'Si no lo quitaste tú, abre la app, revisa tus dispositivos y contacta con soporte.'),
        'tr': ('{{provider}}, {{app_name}} girişinden kaldırıldı',
               'Merhaba {{display_name}},\n\n{{provider}} ile artık {{app_name}} hesabına giriş yapılamaz.',
               'GİRİŞ YÖNTEMİ KALDIRILDI',
               'Bunu sen kaldırmadıysan uygulamayı aç, cihazlarını kontrol et ve destekle iletişime geç.'),
    },
    'account-deletion': {
        'ro': ('Contul tău {{app_name}} va fi șters',
               'Salut {{display_name}},\n\nAi cerut ștergerea contului {{app_name}}. Va fi șters definitiv pe '
               '{{purge_date}}. Până atunci îl poți păstra cu butonul de mai jos sau conectându-te din nou.',
               'ȘTERGEREA CONTULUI',
               'Dacă nu ai cerut tu asta, apasă butonul acum și schimbă-ți parola.'),
        'fr': ('Votre compte {{app_name}} va être supprimé',
               'Bonjour {{display_name}},\n\nVous avez demandé la suppression de votre compte {{app_name}}. Il sera '
               'supprimé définitivement le {{purge_date}}. D’ici là, vous pouvez le garder avec le bouton ci-dessous ou '
               'en vous reconnectant.',
               'SUPPRESSION DU COMPTE',
               'Si vous n’avez rien demandé, utilisez le bouton maintenant et changez votre mot de passe.'),
        'de': ('Dein {{app_name}}-Konto wird gelöscht',
               'Hallo {{display_name}},\n\ndu möchtest dein {{app_name}}-Konto löschen. Es wird am {{purge_date}} '
               'endgültig gelöscht. Bis dahin kannst du es mit dem Button unten oder durch erneutes Anmelden behalten.',
               'KONTOLÖSCHUNG',
               'Wenn du das nicht warst, nutze jetzt den Button und ändere dein Passwort.'),
        'es': ('Tu cuenta de {{app_name}} se eliminará',
               'Hola, {{display_name}}:\n\nPediste eliminar tu cuenta de {{app_name}}. Se eliminará para siempre el '
               '{{purge_date}}. Hasta entonces puedes conservarla con el botón de abajo o volviendo a entrar.',
               'ELIMINACIÓN DE LA CUENTA',
               'Si no lo pediste tú, usa el botón ahora y cambia tu contraseña.'),
        'tr': ('{{app_name}} hesabın silinecek',
               'Merhaba {{display_name}},\n\n{{app_name}} hesabını silmek istedin. Hesabın {{purge_date}} tarihinde '
               'kalıcı olarak silinecek. O zamana kadar aşağıdaki düğmeyle ya da yeniden giriş yaparak hesabını '
               'koruyabilirsin.',
               'HESAP SİLME',
               'Bunu sen istemediysen şimdi düğmeye bas ve şifreni değiştir.'),
    },
}

# template -> locale -> {variable: fallback} (English: MailTemplate.fallbacks)
FALLBACKS = {
    'new-device': {
        'ro': {'device_name': 'un dispozitiv nou', 'device_platform': 'necunoscut', 'signed_in_at': 'acum'},
        'fr': {'device_name': 'un nouvel appareil', 'device_platform': 'inconnu', 'signed_in_at': 'à l’instant'},
        'de': {'device_name': 'ein neues Gerät', 'device_platform': 'unbekannt', 'signed_in_at': 'gerade eben'},
        'es': {'device_name': 'un dispositivo nuevo', 'device_platform': 'desconocido', 'signed_in_at': 'ahora mismo'},
        'tr': {'device_name': 'yeni bir cihaz', 'device_platform': 'bilinmiyor', 'signed_in_at': 'az önce'},
    },
    'account-deletion': {
        'ro': {'purge_date': 'peste 7 zile', 'purge_day': 'peste 7 zile', 'purge_day_long': 'peste 7 zile'},
        'fr': {'purge_date': 'dans 7 jours', 'purge_day': 'dans 7 jours', 'purge_day_long': 'dans 7 jours'},
        'de': {'purge_date': 'in 7 Tagen', 'purge_day': 'in 7 Tagen', 'purge_day_long': 'in 7 Tagen'},
        'es': {'purge_date': 'en 7 días', 'purge_day': 'en 7 días', 'purge_day_long': 'en 7 días'}, 'tr': {'purge_date': '7 gün içinde', 'purge_day': '7 gün içinde', 'purge_day_long': '7 gün içinde'},
    },
}

# button of the kit's emailed links, per template
BUTTONS = {
    'email-verification': {'en': 'Confirm email address', 'ro': 'Confirmă adresa', 'fr': 'Confirmer l’adresse',
                           'de': 'Adresse bestätigen', 'es': 'Confirmar dirección', 'tr': 'Adresi onayla'},
    'password-reset': {'en': 'Choose a new password', 'ro': 'Alege o parolă nouă',
                       'fr': 'Choisir un nouveau mot de passe', 'de': 'Neues Passwort wählen',
                       'es': 'Elegir una contraseña nueva', 'tr': 'Yeni şifre seç'},
    'account-deletion': {'en': 'Keep my account', 'ro': 'Păstrez contul', 'fr': 'Garder mon compte',
                         'de': 'Konto behalten', 'es': 'Conservar mi cuenta', 'tr': 'Hesabımı koru'},
}

# the small fixed words around every email; {app} = brand name
WORDS = {
    'en': dict(
        stop_link='Stop these emails',
        copy_link='If the button does not work, copy and paste this link:',
        account_email='Account email', contact='Contact',
        never_password='{app} will never ask for your password by email.',
        reason='You received this email about your {app} account. {app} will never ask for your password by email.',
        someone='there', email_password='Email and password', a_method='A sign-in method',
        open_app='Open {app} on your phone to see it.',
        notification_note='You get this email because it is turned on in {app} > Notifications. Turn it off there at '
                          'any time.',
        one_click=' Or stop these emails with one click: {link}',
        notification='Notification',
        notification_reason='You received this because email is turned on for it in {app} > Notifications.',
        app_settings='the {app} app settings'),
    'ro': dict(
        stop_link='Oprește-le',
        copy_link='Dacă butonul nu merge, copiază linkul acesta:',
        account_email='Email de cont', contact='Contact',
        never_password='{app} nu îți va cere niciodată parola pe email.',
        reason='Ai primit acest email despre contul tău {app}. {app} nu îți va cere niciodată parola pe email.',
        someone='prietene', email_password='Email și parolă', a_method='O metodă de conectare',
        open_app='Deschide {app} pe telefon ca s-o vezi.',
        notification_note='Primești acest email pentru că e pornit în {app} > Notificări. Îl poți opri oricând de acolo.',
        one_click=' Sau oprește-le cu un clic: {link}',
        notification='Notificare',
        notification_reason='Ai primit asta pentru că emailul e pornit pentru ea în {app} > Notificări.',
        app_settings='setările aplicației {app}'),
    'fr': dict(
        stop_link='Arrêter ces e-mails',
        copy_link='Si le bouton ne fonctionne pas, copiez ce lien :',
        account_email='E-mail du compte', contact='Contact',
        never_password='{app} ne vous demandera jamais votre mot de passe par e-mail.',
        reason='Vous recevez cet e-mail au sujet de votre compte {app}. {app} ne vous demandera jamais votre mot de '
               'passe par e-mail.',
        someone='à vous', email_password='E-mail et mot de passe', a_method='Une méthode de connexion',
        open_app='Ouvrez {app} sur votre téléphone pour la voir.',
        notification_note='Vous recevez cet e-mail car il est activé dans {app} > Notifications. Vous pouvez le '
                          'désactiver à tout moment.',
        one_click=' Ou arrêtez ces e-mails en un clic : {link}',
        notification='Notification',
        notification_reason='Vous recevez ceci car l’e-mail est activé pour cette notification dans {app} > '
                            'Notifications.',
        app_settings='les réglages de l’app {app}'),
    'de': dict(
        stop_link='Diese E-Mails stoppen',
        copy_link='Falls der Button nicht funktioniert, kopiere diesen Link:',
        account_email='Konto-E-Mail', contact='Kontakt',
        never_password='{app} fragt nie per E-Mail nach deinem Passwort.',
        reason='Du erhältst diese E-Mail zu deinem {app}-Konto. {app} fragt nie per E-Mail nach deinem Passwort.',
        someone='du', email_password='E-Mail und Passwort', a_method='Eine Anmeldemethode',
        open_app='Öffne {app} auf deinem Handy, um sie zu sehen.',
        notification_note='Du erhältst diese E-Mail, weil sie in {app} > Benachrichtigungen aktiviert ist. Du kannst '
                          'sie dort jederzeit abschalten.',
        one_click=' Oder stoppe diese E-Mails mit einem Klick: {link}',
        notification='Benachrichtigung',
        notification_reason='Du erhältst das, weil E-Mail dafür in {app} > Benachrichtigungen aktiviert ist.',
        app_settings='die Einstellungen der {app}-App'),
    'es': dict(
        stop_link='Dejar de recibirlos',
        copy_link='Si el botón no funciona, copia este enlace:',
        account_email='Correo de la cuenta', contact='Contacto',
        never_password='{app} nunca te pedirá tu contraseña por correo.',
        reason='Recibes este correo sobre tu cuenta de {app}. {app} nunca te pedirá tu contraseña por correo.',
        someone='amigo', email_password='Correo y contraseña', a_method='Un método de acceso',
        open_app='Abre {app} en tu móvil para verla.',
        notification_note='Recibes este correo porque está activado en {app} > Notificaciones. Puedes desactivarlo ahí '
                          'cuando quieras.',
        one_click=' O deja de recibirlos con un clic: {link}',
        notification='Notificación',
        notification_reason='Recibes esto porque el correo está activado para ello en {app} > Notificaciones.',
        app_settings='los ajustes de la app {app}'),
    'tr': dict(
        stop_link='Bu e-postaları durdur',
        copy_link='Düğme çalışmazsa bu bağlantıyı kopyala:',
        account_email='Hesap e-postası', contact='İletişim',
        never_password='{app} şifreni asla e-postayla istemez.',
        reason='{app} hesabınla ilgili bu e-postayı aldın. {app} şifreni asla e-postayla istemez.',
        someone='dostum', email_password='E-posta ve şifre', a_method='Bir giriş yöntemi',
        open_app='Görmek için telefonunda {app} uygulamasını aç.',
        notification_note='Bu e-postayı {app} > Bildirimler bölümünde açık olduğu için alıyorsun. İstediğin zaman '
                          'oradan kapatabilirsin.',
        one_click=' Ya da bu e-postaları tek tıkla durdur: {link}',
        notification='Bildirim',
        notification_reason='Bunu, {app} > Bildirimler bölümünde e-posta açık olduğu için aldın.',
        app_settings='{app} uygulama ayarları'),
}

TEST_PUSH = {
    'en': ('{app}', 'Notifications work on this phone.'),
    'ro': ('{app}', 'Notificările merg pe telefonul ăsta.'),
    'fr': ('{app}', 'Les notifications fonctionnent sur ce téléphone.'),
    'de': ('{app}', 'Benachrichtigungen funktionieren auf diesem Handy.'),
    'es': ('{app}', 'Las notificaciones funcionan en este móvil.'),
    'tr': ('{app}', 'Bildirimler bu telefonda çalışıyor.'),
}


def words(locale):
    """The fixed words of one language (English when unknown)."""
    return WORDS.get(locale) or WORDS['en']


def check():
    """Every language has every entry and the same placeholders as English (run by the tests)."""
    import re
    from . import templates
    problems = []
    for key, by_locale in CORE_TEXTS.items():
        base = templates.CORE[key]
        wanted = [set(re.findall(r'\{\{[a-z0-9_]+\}\}', text)) for text in (base.subject, base.body)]
        for locale in LANGUAGES[1:]:
            entry = by_locale.get(locale)
            if entry is None or len(entry) != 4 or not all(entry):
                problems.append(key + ':' + locale + ' missing')
                continue
            for index in (0, 1):
                if set(re.findall(r'\{\{[a-z0-9_]+\}\}', entry[index])) != wanted[index]:
                    problems.append(key + ':' + locale + ' placeholders')
    for locale in LANGUAGES:
        if set(WORDS.get(locale, {})) != set(WORDS['en']):
            problems.append('words:' + locale)
    return problems


# 0.4.0 (Brand.friendly_values): dates, times and device platforms in words
MONTHS = {
    'en': ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
           'November', 'December'),
    'ro': ('ianuarie', 'februarie', 'martie', 'aprilie', 'mai', 'iunie', 'iulie', 'august', 'septembrie',
           'octombrie', 'noiembrie', 'decembrie'),
    'fr': ('janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
           'novembre', 'décembre'),
    'de': ('Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober',
           'November', 'Dezember'),
    'es': ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
           'noviembre', 'diciembre'),
    'tr': ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım',
           'Aralık'),
}
SHORT_MONTHS = {
    'en': ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'),
    'ro': ('ian.', 'feb.', 'mar.', 'apr.', 'mai', 'iun.', 'iul.', 'aug.', 'sept.', 'oct.', 'nov.', 'dec.'),
    'fr': ('janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'),
    'de': ('Jan.', 'Feb.', 'März', 'Apr.', 'Mai', 'Juni', 'Juli', 'Aug.', 'Sept.', 'Okt.', 'Nov.', 'Dez.'),
    'es': ('ene.', 'feb.', 'mar.', 'abr.', 'may.', 'jun.', 'jul.', 'ago.', 'sept.', 'oct.', 'nov.', 'dic.'),
    'tr': ('Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'),
}
# Monday first, as date.weekday()
WEEKDAYS = {
    'en': ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'),
    'ro': ('luni', 'marți', 'miercuri', 'joi', 'vineri', 'sâmbătă', 'duminică'),
    'fr': ('lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'),
    'de': ('Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag'),
    'es': ('lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'),
    'tr': ('Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'),
}
# {weekday} {day} {month} / {day} {short}: 'Saturday 12 December', '12 Dec'
DATE_LONG = {'en': '{weekday} {day} {month}', 'ro': '{weekday}, {day} {month}', 'fr': '{weekday} {day} {month}',
             'de': '{weekday}, {day}. {month}', 'es': '{weekday} {day} de {month}', 'tr': '{day} {month} {weekday}'}
DATE_SHORT = {'en': '{day} {month}', 'ro': '{day} {month}', 'fr': '{day} {month}', 'de': '{day}. {month}',
              'es': '{day} {month}', 'tr': '{day} {month}'}
# {day} {month}: '12 December', '12 de diciembre'
DAY_MONTH = {'en': '{day} {month}', 'ro': '{day} {month}', 'fr': '{day} {month}', 'de': '{day}. {month}',
             'es': '{day} de {month}', 'tr': '{day} {month}'}
PLATFORMS = {'android': 'Android', 'ios': 'iOS', 'web': 'Web', 'macos': 'macOS', 'windows': 'Windows',
             'linux': 'Linux'}
