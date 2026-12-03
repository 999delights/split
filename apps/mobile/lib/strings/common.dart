// Split's words outside the groups: the welcome, the top bar, the drawer, Settings, the account (lib/strings.dart).
// Order of each list: en, ro, fr, de, es, tr.

const commonStrings = <String, List<String>>{
  'common.cancel': ['Cancel', 'Anulează', 'Annuler', 'Abbrechen', 'Cancelar', 'Vazgeç'],
  'common.confirm': ['Confirm', 'Confirmă', 'Confirmer', 'Bestätigen', 'Confirmar', 'Onayla'],
  'common.create': ['Create', 'Creează', 'Créer', 'Erstellen', 'Crear', 'Oluştur'],
  'common.save': ['Save', 'Salvează', 'Enregistrer', 'Speichern', 'Guardar', 'Kaydet'],
  'common.saving': ['Saving…', 'Se salvează…', 'Enregistrement…', 'Wird gespeichert…', 'Guardando…', 'Kaydediliyor…'],
  'common.back': ['Back', 'Înapoi', 'Retour', 'Zurück', 'Atrás', 'Geri'],
  'common.ok': ['OK', 'OK', 'OK', 'OK', 'Aceptar', 'Tamam'],
  'common.loading': ['Loading…', 'Se încarcă…', 'Chargement…', 'Wird geladen…', 'Cargando…', 'Yükleniyor…'],
  'common.continue': ['Continue', 'Continuă', 'Continuer', 'Weiter', 'Continuar', 'Devam'],
  'common.edit': ['Edit', 'Editează', 'Modifier', 'Bearbeiten', 'Editar', 'Düzenle'],

  // the welcome screen
  'welcome.tagline': [
    'Split expenses with any group.', 'Împarte cheltuielile cu orice grup.',
    "Partagez les dépenses avec n'importe quel groupe.", 'Teile Ausgaben mit jeder Gruppe.',
    'Divide gastos con cualquier grupo.', 'Harcamaları her grupla paylaş.'
  ],
  'welcome.sign_up_with': [
    'Sign up with {method}', 'Înscrie-te cu {method}', "S'inscrire avec {method}", 'Mit {method} registrieren',
    'Regístrate con {method}', '{method} ile kaydol'
  ],
  'welcome.sign_in_with': [
    'Sign in with {method}', 'Conectează-te cu {method}', 'Se connecter avec {method}', 'Mit {method} anmelden',
    'Inicia sesión con {method}', '{method} ile giriş yap'
  ],
  'welcome.email': ['Email', 'email', 'e-mail', 'E-Mail', 'email', 'e-posta'],
  'welcome.have_account': [
    'Already have an account?', 'Ai deja cont?', 'Vous avez déjà un compte ?', 'Schon ein Konto?', '¿Ya tienes cuenta?',
    'Hesabın var mı?'
  ],
  'welcome.no_account': [
    "Don't have an account?", 'Nu ai cont?', 'Pas encore de compte ?', 'Noch kein Konto?', '¿No tienes cuenta?',
    'Hesabın yok mu?'
  ],
  'welcome.sign_in': ['Sign in.', 'Conectează-te.', 'Se connecter.', 'Anmelden.', 'Inicia sesión.', 'Giriş yap.'],
  'welcome.sign_up': ['Sign up.', 'Înscrie-te.', "S'inscrire.", 'Registrieren.', 'Regístrate.', 'Kaydol.'],
  'welcome.not_connected': [
    '{method} sign-in comes after the v0 review. Use the local preview below.',
    'Conectarea cu {method} vine după revizia v0. Folosește previzualizarea locală de mai jos.',
    "La connexion avec {method} arrivera après la revue v0. Utilisez l'aperçu local ci-dessous.",
    'Die Anmeldung mit {method} kommt nach der v0-Prüfung. Nutze die lokale Vorschau unten.',
    'El inicio de sesión con {method} llegará tras la revisión v0. Usa la vista previa local de abajo.',
    '{method} ile giriş v0 incelemesinden sonra gelecek. Aşağıdaki yerel önizlemeyi kullan.'
  ],
  'welcome.preview': [
    'Open local v0 preview', 'Deschide previzualizarea locală v0', "Ouvrir l'aperçu local v0", 'Lokale v0-Vorschau öffnen',
    'Abrir vista previa local v0', 'Yerel v0 önizlemesini aç'
  ],
  'welcome.google_not_configured': [
    'Google sign-in is not set up for this version of the app.',
    'Conectarea cu Google nu e pregătită pentru această versiune a aplicației.',
    "La connexion Google n'est pas configurée pour cette version de l'app.",
    'Die Google-Anmeldung ist für diese App-Version nicht eingerichtet.',
    'El inicio de sesión con Google no está configurado en esta versión de la app.',
    'Google ile giriş bu uygulama sürümünde ayarlı değil.'
  ],
  'welcome.apple_not_configured': [
    'Apple sign-in is not set up for this version of the app.',
    'Conectarea cu Apple nu e pregătită pentru această versiune a aplicației.',
    "La connexion Apple n'est pas configurée pour cette version de l'app.",
    'Die Apple-Anmeldung ist für diese App-Version nicht eingerichtet.',
    'El inicio de sesión con Apple no está configurado en esta versión de la app.',
    'Apple ile giriş bu uygulama sürümünde ayarlı değil.'
  ],
  'welcome.email_not_configured': [
    'Email is not set up on this server yet.', 'Emailul nu e încă pregătit pe acest server.',
    "L'e-mail n'est pas encore configuré sur ce serveur.", 'E-Mail ist auf diesem Server noch nicht eingerichtet.',
    'El correo aún no está configurado en este servidor.', 'E-posta bu sunucuda henüz ayarlı değil.'
  ],

  // answers of the Split server
  'api.sign_in': [
    'Sign in to continue.', 'Conectează-te ca să continui.', 'Connectez-vous pour continuer.',
    'Melde dich an, um weiterzumachen.', 'Inicia sesión para continuar.', 'Devam etmek için giriş yap.'
  ],
  'api.failed': [
    'Something went wrong. Please try again.', 'Ceva n-a mers. Încearcă din nou.', "Une erreur s'est produite. Réessayez.",
    'Etwas ist schiefgelaufen. Versuch es noch mal.', 'Algo salió mal. Inténtalo de nuevo.', 'Bir şeyler ters gitti. Tekrar dene.'
  ],
  'api.offline': [
    "Can't reach Split. Check the connection and try again.",
    'Nu pot ajunge la Split. Verifică conexiunea și încearcă din nou.',
    'Split est injoignable. Vérifiez la connexion et réessayez.',
    'Split ist nicht erreichbar. Prüf die Verbindung und versuch es noch mal.',
    'No se puede conectar con Split. Revisa la conexión e inténtalo de nuevo.',
    "Split'e ulaşılamıyor. Bağlantıyı kontrol edip tekrar dene."
  ],

  // the top bar and the drawer
  'home.new_group': ['New group', 'Grup nou', 'Nouveau groupe', 'Neue Gruppe', 'Nuevo grupo', 'Yeni grup'],
  'drawer.you': ['You', 'Tu', 'Vous', 'Du', 'Tú', 'Sen'],
  'drawer.account_line': [
    'Sign-in methods, phones', 'Metode de conectare, telefoane', 'Méthodes de connexion, téléphones',
    'Anmeldemethoden, Telefone', 'Métodos de inicio de sesión, teléfonos', 'Giriş yöntemleri, telefonlar'
  ],
  'drawer.groups': ['Groups', 'Grupuri', 'Groupes', 'Gruppen', 'Grupos', 'Gruplar'],
  'drawer.groups_line': [
    'Your groups and balances', 'Grupurile și soldurile tale', 'Vos groupes et soldes', 'Deine Gruppen und Salden',
    'Tus grupos y saldos', 'Grupların ve bakiyelerin'
  ],
  'nav.settings': ['Settings', 'Setări', 'Réglages', 'Einstellungen', 'Ajustes', 'Ayarlar'],
  'drawer.settings_line': [
    'Nickname, appearance, notifications', 'Poreclă, aspect, notificări', 'Pseudo, apparence, notifications',
    'Spitzname, Aussehen, Mitteilungen', 'Apodo, apariencia, notificaciones', 'Takma ad, görünüm, bildirimler'
  ],
  'lang.label': [
    'Language: {language}', 'Limbă: {language}', 'Langue : {language}', 'Sprache: {language}', 'Idioma: {language}',
    'Dil: {language}'
  ],
  'lang.like_phone': ['like the phone', 'ca telefonul', 'comme le téléphone', 'wie das Handy', 'como el móvil', 'telefonla aynı'],
  'lang.phone_chip': ['Like the phone', 'Ca telefonul', 'Comme le téléphone', 'Wie das Handy', 'Como el móvil', 'Telefonla aynı'],

  // Settings
  'settings.nickname': ['Nickname', 'Poreclă', 'Pseudo', 'Spitzname', 'Apodo', 'Takma ad'],
  'settings.your_nickname': ['Your nickname', 'Porecla ta', 'Votre pseudo', 'Dein Spitzname', 'Tu apodo', 'Takma adın'],
  'settings.notifications': ['Notifications', 'Notificări', 'Notifications', 'Mitteilungen', 'Notificaciones', 'Bildirimler'],
  'settings.appearance': ['Appearance', 'Aspect', 'Apparence', 'Aussehen', 'Apariencia', 'Görünüm'],
  'settings.better': ['Make it better', 'Fă-o mai bună', 'Améliorez-la', 'Mach sie besser', 'Mejórala', 'Daha iyi yap'],
  'settings.push': [
    'Push notifications', 'Notificări push', 'Notifications push', 'Push-Mitteilungen', 'Notificaciones push',
    'Anlık bildirimler'
  ],
  'settings.email': [
    'Email notifications', 'Notificări pe email', 'Notifications par e-mail', 'E-Mail-Mitteilungen',
    'Notificaciones por correo', 'E-posta bildirimleri'
  ],
  'settings.theme': ['Theme', 'Temă', 'Thème', 'Design', 'Tema', 'Tema'],
  'theme.system': ['System', 'Sistem', 'Système', 'System', 'Sistema', 'Sistem'],
  'theme.light': ['Light', 'Luminoasă', 'Clair', 'Hell', 'Claro', 'Açık'],
  'theme.dark': ['Dark', 'Întunecată', 'Sombre', 'Dunkel', 'Oscuro', 'Koyu'],
  'settings.report': [
    'Report a problem', 'Raportează o problemă', 'Signaler un problème', 'Problem melden', 'Informar de un problema',
    'Sorun bildir'
  ],
  'soon.generic': [
    'This feature is not available yet.', 'Funcția nu e încă disponibilă.', "Cette fonction n'est pas encore disponible.",
    'Diese Funktion gibt es noch nicht.', 'Esta función aún no está disponible.', 'Bu özellik henüz yok.'
  ],

  // Delete account (the kit's screen lists these)
  'account.deleted.account': [
    'Your account and every way to sign in', 'Contul tău și toate modurile de conectare',
    'Votre compte et tous les moyens de connexion', 'Dein Konto und jede Anmeldemethode',
    'Tu cuenta y todas las formas de iniciar sesión', 'Hesabın ve tüm giriş yöntemleri'
  ],
  'account.deleted.members': [
    'Your link to your participants in each group', 'Legătura ta cu participanții tăi din fiecare grup',
    'Le lien avec vos participants dans chaque groupe', 'Die Verbindung zu deinen Teilnehmern in jeder Gruppe',
    'Tu vínculo con tus participantes en cada grupo', 'Her gruptaki katılımcılarınla bağın'
  ],
  'account.kept.groups': [
    'Groups and their payments: they stay for the others in them',
    'Grupurile și plățile lor: rămân pentru ceilalți din ele',
    'Les groupes et leurs paiements : ils restent pour les autres membres',
    'Gruppen und ihre Zahlungen: Sie bleiben für die anderen',
    'Los grupos y sus pagos: se quedan para los demás',
    'Gruplar ve ödemeleri: diğerleri için kalır'
  ],
};
