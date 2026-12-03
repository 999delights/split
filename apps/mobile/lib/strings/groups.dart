// Split's words for groups, expenses and settling up (lib/strings.dart). Order of each list: en, ro, fr, de, es, tr.

const groupStrings = <String, List<String>>{
  // Home
  'home.settled': ['settled', 'achitat', 'à jour', 'ausgeglichen', 'saldado', 'ödeşildi'],
  'home.you_owe': ['You owe', 'Datorezi', 'Vous devez', 'Du schuldest', 'Debes', 'Borcun'],
  'home.owed': ["You're owed", 'Ți se datorează', 'On vous doit', 'Dir schuldet man', 'Te deben', 'Alacağın'],
  'home.first_group': [
    'Create your first group', 'Creează primul tău grup', 'Créez votre premier groupe', 'Erstelle deine erste Gruppe',
    'Crea tu primer grupo', 'İlk grubunu oluştur'
  ],
  'home.users.one': ['{n} user', '{n} utilizator', '{n} utilisateur', '{n} Person', '{n} usuario', '{n} kişi'],
  'home.users.other': ['{n} users', '{n} utilizatori', '{n} utilisateurs', '{n} Personen', '{n} usuarios', '{n} kişi'],
  'home.payments.one': ['{n} payment', '{n} plată', '{n} paiement', '{n} Zahlung', '{n} pago', '{n} ödeme'],
  'home.payments.other': ['{n} payments', '{n} plăți', '{n} paiements', '{n} Zahlungen', '{n} pagos', '{n} ödeme'],

  // a new group, its settings, a new participant
  'group.new_title': ['new group', 'grup nou', 'nouveau groupe', 'neue Gruppe', 'nuevo grupo', 'yeni grup'],
  'group.name_question': [
    'What is the group name?', 'Cum se numește grupul?', 'Quel est le nom du groupe ?', 'Wie heißt die Gruppe?',
    '¿Cómo se llama el grupo?', 'Grubun adı ne?'
  ],
  'group.name_title': ['Group name', 'Numele grupului', 'Nom du groupe', 'Gruppenname', 'Nombre del grupo', 'Grup adı'],
  'group.settings': [
    'Group settings', 'Setările grupului', 'Réglages du groupe', 'Gruppeneinstellungen', 'Ajustes del grupo', 'Grup ayarları'
  ],
  'group.invite': ['Invite', 'Invită', 'Inviter', 'Einladen', 'Invitar', 'Davet et'],
  'group.invitations': ['Invitations', 'Invitații', 'Invitations', 'Einladungen', 'Invitaciones', 'Davetler'],
  'group.invitations_soon': [
    'Group invitations are not available yet. You can add a participant using Create.',
    'Invitațiile în grup nu sunt încă disponibile. Poți adăuga o persoană cu Creează.',
    'Les invitations ne sont pas encore disponibles. Vous pouvez ajouter un participant avec Créer.',
    'Gruppeneinladungen gibt es noch nicht. Mit Erstellen kannst du jemanden hinzufügen.',
    'Las invitaciones aún no están disponibles. Puedes añadir a alguien con Crear.',
    'Grup davetleri henüz yok. Oluştur ile birini ekleyebilirsin.'
  ],
  'group.delete': ['Delete group', 'Șterge grupul', 'Supprimer le groupe', 'Gruppe löschen', 'Eliminar grupo', 'Grubu sil'],
  'group.delete_text': [
    'This will delete the group for all users involved', 'Grupul se șterge pentru toți cei din el',
    'Le groupe sera supprimé pour tous ses membres', 'Die Gruppe wird für alle Mitglieder gelöscht',
    'El grupo se eliminará para todos sus miembros', 'Grup, içindeki herkes için silinir'
  ],
  'member.new_title': ['new user', 'persoană nouă', 'nouvelle personne', 'neue Person', 'nueva persona', 'yeni kişi'],
  'member.prompt': [
    'Throw his nickname', 'Scrie-i porecla', 'Donnez son surnom', 'Gib den Spitznamen ein', 'Escribe su apodo',
    'Takma adını yaz'
  ],
  'member.hint': ["ex. 'John'", "ex. 'Ion'", "ex. 'Jean'", "z. B. 'Max'", "ej. 'Juan'", "örn. 'Ali'"],
  'member.me': ['Me', 'Eu', 'Moi', 'Ich', 'Yo', 'Ben'],
  'member.unknown': ['Participant', 'Participant', 'Participant', 'Teilnehmer', 'Participante', 'Katılımcı'],

  // a new expense
  'expense.title': ['split bill', 'împarte nota', "partager l'addition", 'Rechnung teilen', 'dividir cuenta', 'hesabı böl'],
  'expense.review': ['split review', 'verificare', 'vérification', 'Überprüfung', 'revisión', 'kontrol'],
  'expense.what_for': ['What is this for?', 'Pentru ce e?', "C'est pour quoi ?", 'Wofür ist das?', '¿Para qué es?', 'Bu ne için?'],
  'expense.hint': ["ex.'Groceries'", "ex. 'Cumpărături'", "ex. 'Courses'", "z. B. 'Einkauf'", "ej. 'Compras'", "örn. 'Market'"],
  'expense.how_much': [
    'How much was\n{name}?', 'Cât a costat\n{name}?', 'Combien a coûté\n{name} ?', 'Wie viel hat\n{name} gekostet?',
    '¿Cuánto costó\n{name}?', '{name}\nne kadar tuttu?'
  ],
  'expense.splitting': [
    'Splitting {amount}\nwith', 'Împart {amount}\ncu', 'Partager {amount}\navec', '{amount} teilen\nmit',
    'Dividir {amount}\ncon', '{amount} bölüşülsün\nkiminle'
  ],
  'expense.split': ['Split', 'Împarte', 'Partager', 'Teilen', 'Dividir', 'Böl'],
  'expense.split_with': ['Split with {n}', 'Împarte cu {n}', 'Partager avec {n}', 'Mit {n} teilen', 'Dividir con {n}', '{n} kişiyle böl'],
  'expense.amount_zero': [
    'Enter an amount greater than zero.', 'Scrie o sumă mai mare ca zero.', 'Saisissez un montant supérieur à zéro.',
    'Gib einen Betrag über null ein.', 'Escribe un importe mayor que cero.', 'Sıfırdan büyük bir tutar gir.'
  ],
  'expense.decimals': [
    'Use at most two decimals.', 'Folosește cel mult două zecimale.', 'Deux décimales au maximum.',
    'Höchstens zwei Nachkommastellen.', 'Usa como máximo dos decimales.', 'En fazla iki ondalık kullan.'
  ],

  // a group: stats, activity, settling up
  'stats.title': [
    "{name}'s stats", 'Statisticile lui {name}', 'Les stats de {name}', 'Statistik von {name}', 'Estadísticas de {name}',
    '{name} istatistikleri'
  ],
  'group.spent': ['Spent', 'Cheltuit', 'Dépensé', 'Ausgegeben', 'Gastado', 'Harcanan'],
  'group.not_linked': [
    'Your participant has not been linked to this group.', 'Participantul tău nu a fost legat de acest grup.',
    "Votre participant n'est pas encore lié à ce groupe.", 'Dein Teilnehmer ist noch nicht mit dieser Gruppe verknüpft.',
    'Tu participante aún no está vinculado a este grupo.', 'Katılımcın bu gruba henüz bağlanmadı.'
  ],
  'group.spend': ['Spend', 'Cheltuială', 'Dépense', 'Ausgabe', 'Gasto', 'Harcama'],
  'group.stats': ['stats', 'statistici', 'stats', 'Statistik', 'estadísticas', 'istatistik'],
  'group.activity': ['activity', 'activitate', 'activité', 'Aktivität', 'actividad', 'hareketler'],
  'group.alone': [
    "You're the only one here", 'Ești singur aici', 'Vous êtes seul ici', 'Du bist allein hier', 'Estás solo aquí',
    'Burada yalnızsın'
  ],
  'group.even': ['we good', 'suntem chit', 'on est quittes', 'alles gut', 'estamos bien', 'ödeştik'],
  'group.owes_you': ['owes you', 'îți datorează', 'vous doit', 'schuldet dir', 'te debe', 'sana borçlu'],
  'group.is_owed': ['is owed', 'i se datorează', 'on lui doit', 'bekommt Geld', 'le deben', 'alacaklı'],
  'group.settled_up': ['Settled Up', 'Achitat', 'Réglé', 'Beglichen', 'Saldado', 'Ödeşildi'],
  'settle.title': [
    'Payment has been made', 'Plata a fost făcută', 'Le paiement a été fait', 'Die Zahlung ist erfolgt',
    'El pago se ha hecho', 'Ödeme yapıldı'
  ],
  'activity.empty': [
    'no payments yet', 'încă nicio plată', 'pas encore de paiement', 'noch keine Zahlungen', 'aún no hay pagos',
    'henüz ödeme yok'
  ],
  'activity.get_back': ['You get back', 'Primești înapoi', 'Vous récupérez', 'Du bekommst zurück', 'Recuperas', 'Geri alacağın'],
  'payment.by': ['by {name}', 'de {name}', 'par {name}', 'von {name}', 'por {name}', 'ödeyen: {name}'],
  'payment.me': ['me', 'mine', 'moi', 'mir', 'mí', 'ben'],
  'payment.with': ['with {n}', 'cu {n}', 'avec {n}', 'mit {n}', 'con {n}', '{n} kişiyle'],
  'payment.who_paid': ['Who paid?', 'Cine a plătit?', 'Qui a payé ?', 'Wer hat bezahlt?', '¿Quién pagó?', 'Kim ödedi?'],
};
