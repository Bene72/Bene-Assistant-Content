# Agent Ben&Fit

Ton assistant personnel, propulsé par Claude, à qui tu parles sur Telegram.
Un seul agent, plusieurs compétences :

| Compétence | Ce qu'il fait | À configurer |
|---|---|---|
| Discussion + recherche web | Répond, cherche sur le web, lit des pages | rien |
| Mémoire | Retient ce que tu lui demandes (« retiens que… ») | rien |
| Automatisations | Tâches récurrentes envoyées sur Telegram | rien |
| Coaching | Lit ton dashboard Supabase (athlètes, cycles, workouts). Crée des cycles, ajoute ou **modifie des séances** après ton `/ok` | `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` |
| Dev | Lit tes repos, crée des issues, propose du code via Pull Request (jamais de push direct sur main) | `GITHUB_TOKEN` |

Les compétences non configurées sont simplement désactivées.

---

## Coût : 0 € en plus

L'agent utilise **ton abonnement Claude** (via Claude Code, inclus dans l'installation). Ce qu'il consomme est pris sur le même quota que tes discussions avec Claude. Si tu atteins la limite, il te le dit et refonctionne quand le quota se recharge.

Usage strictement perso : toi seul lui parles. Si un jour d'autres personnes (athlètes) doivent lui parler, passe en mode clé API (`AUTH_MODE=api` dans `.env`).

## Installation sur Windows (10 minutes)

### 1. Crée ton bot Telegram
1. Dans Telegram, ouvre **@BotFather**, envoie `/newbot`.
2. Choisis un nom (ex. *Ben&Fit Agent*) et un identifiant finissant par `bot`.
3. Garde le token qu'il te donne (`123456:ABC…`).

### 2. Installe
1. Dézippe le dossier où tu veux (ex. `Documents\benfit-agent`).
2. Double-clique sur **`install.bat`**. Il installe Python si besoin, puis les dépendances (quelques minutes, Claude Code pèse ~400 Mo).
   (Si Windows affiche « Windows a protégé votre ordinateur » : *Informations complémentaires* > *Exécuter quand même*.)
3. **Connexion à ton compte Claude** : ton navigateur s'ouvre, connecte-toi et autorise. Un jeton `sk-ant-oat…` s'affiche dans la fenêtre : copie-le et colle-le quand on te le demande (clic droit = coller). Il est enregistré automatiquement.
   (Si ça rate, relance juste `connexion_claude.bat`.)
4. Le Bloc-notes s'ouvre sur `.env` : colle le token Telegram à la ligne `TELEGRAM_BOT_TOKEN=`, enregistre.

### 3. Lance

1. Double-clique sur **`start.bat`**. Une fenêtre noire s'ouvre : l'agent tourne tant qu'elle est ouverte.
2. Dans Telegram, ouvre ton bot et écris `/start`. Il te répond ton **identifiant Telegram**.
3. Colle cet identifiant dans `.env` à la ligne `ALLOWED_USER_IDS=`, enregistre, ferme la fenêtre noire et relance `start.bat`.

C'est prêt. Seul toi peux lui parler.

**Lancement automatique au démarrage de Windows** : double-clique sur `demarrage_auto_windows.bat` (relance-le pour désactiver).

---

## Brief du matin et journal

Chaque jour à 7h30 (réglable avec `BRIEF_TIME` dans `.env`), l'agent t'envoie :
☀️ la date, la fête du jour et les jours fériés · 📅 tes rendez-vous · ✅ tes tâches (en retard, du jour) · 🎂 les anniversaires des 7 prochains jours · 🌍 5 actus · 💬 une phrase d'élan.

Tape `/brief` pour l'avoir tout de suite en texte, `/brief vocal` (ou `/briefvocal`) en note vocale, `/brief les deux` pour les deux. Pour le brief automatique, choisis avec `BRIEF_FORMAT=texte`, `vocal` ou `les deux` dans `.env`. Tu peux aussi demander n'importe quelle réponse « en vocal ».

Pour le remplir, parle-lui normalement :
- « Rappelle-moi d'appeler le comptable jeudi » : ajouté à la to-do
- « C'est fait pour le comptable » : coché
- « L'anniversaire de ma mère c'est le 14 mars 1968 » : enregistré, rappelé chaque année avec son âge
- Le soir : « Journée solide, PR au squat, mais crevé » : il te propose de l'ajouter à ton journal. « Fais-moi le bilan de ma semaine » : il relit ton journal.

### Brancher ton agenda (lecture seule)

**Google Agenda** (sur ordinateur) : calendar.google.com > roue dentée > *Paramètres* > clique sur ton agenda à gauche > section *Intégrer l'agenda* > copie l'**Adresse secrète au format iCal**.
**iPhone / iCloud** : app Calendrier > *Calendriers* > (i) à côté de l'agenda > active *Calendrier public* > partage le lien (remplace `webcal://` par `https://`, l'agent le fait aussi tout seul).
**Outlook** : *Paramètres* > *Calendrier* > *Calendriers partagés* > *Publier un calendrier* > lien ICS.

Colle le ou les liens dans `.env` :
```
CALENDARS=Perso=https://...ics, Pro=https://...ics
```
Garde ces liens secrets : quiconque les a peut lire l'agenda.

## Bilans des athlètes

- `/bilans` : qui a fait son bilan entre vendredi et lundi (scores et signaux à surveiller), et qui ne l'a pas encore fait. Le récap arrive aussi tout seul le lundi à 20h (`BILANS_CRON` dans `.env`).
- « Réponse pour Wissam » / « prépare-moi une réponse pour Léa » : l'agent lit son dernier bilan, le compare aux précédents, regarde ses séances, puis rédige le message prêt à copier-coller, comme si c'était toi.
- « Analyse le bilan de Wissam » : analyse détaillée (faits, hypothèses, priorités).

La posture de coach (ton, règles de rédaction, sécurité) est dans `agent/prompts/coach.md` : tu peux la modifier librement avec le Bloc-notes, puis relancer l'agent.

## Jarvis : vocaux, mails et maison

Ton agent s'appelle maintenant **Jarvis** (nom réglable avec `ASSISTANT_NAME`). Pour renommer aussi le bot dans Telegram : envoie `/setname` à @BotFather, choisis ton bot, tape « Jarvis ».

### Lui parler en vocal (rien à installer)
Envoie-lui une **note vocale Telegram** : il l'écoute, affiche ce qu'il a compris (🎙 « … »), puis répond en vocal et en texte (`VOICE_REPLY=voix`, `texte` ou `les deux`).
- La reconnaissance vocale tourne **sur ta machine** : tes vocaux ne sont envoyés nulle part. Au premier vocal, il télécharge le modèle (~460 Mo, une seule fois).
- Ses réponses vocales passent par la voix Microsoft. Si la réponse contient des données clients, elle reste en texte (`TTS_CLIENT_DATA`).

### Gmail (lecture + envoi après ton /ok)
1. Active la **validation en deux étapes** sur ton compte Google : myaccount.google.com > Sécurité.
2. Va sur **myaccount.google.com/apppasswords**, nomme-le « Jarvis », clique sur Créer : Google affiche un mot de passe de **16 lettres**.
3. Double-clique sur `modifier_cle.bat` : **Ton adresse Gmail**, puis **Mot de passe d'application** (colle les 16 lettres).
4. Relance `start.bat`, puis `/diag` : « Gmail » en vert.

Ensuite : « quoi de neuf dans mes mails ? », « cherche la facture Free », « réponds à Marie que jeudi 18h c'est bon ». Jarvis ne marque rien comme lu. Pour envoyer, il te montre le mail exact (destinataire, objet, texte complet), et rien ne part sans ton `/ok`. Tes mails non lus des dernières 24 h apparaissent aussi dans le brief du matin.
Pour couper l'accès à tout moment, supprime le mot de passe d'application sur la même page Google.

### La maison (Home Assistant)
Lumières, capteurs de mouvement, routines, enceinte « Hey Jarvis » : tout est expliqué dans **[`domotique/README.md`](domotique/README.md)** (matériel à acheter, installation, automatisations prêtes à coller).

## Programmation des cycles

- `/cycle Wissam 5 semaines, focus force, ménager le genou` (ou en langage normal) : l'agent relit ta doctrine, lit les bilans, les logs et le programme en cours de l'athlète, construit le cycle, puis t'envoie le récapitulatif complet.
- Rien n'est écrit sans ton `/ok`. Après validation, les séances sont créées en **cycle futur** : l'athlète ne voit rien. Tu relis dans l'app (fiche athlète, onglet Programme, cycle futur) et tu cliques sur **Activer** quand tu veux.
- « Annule le dernier cycle » retire ce brouillon, tant qu'il n'a pas été activé.
- Structures gérées, au format exact de ton app : exercices classiques, Superset, Giant Set, Drop Set, et les Workout Blocks (For Time, RFT, AMRAP, EMOM, Tabata, Death By) avec rounds, durée, repos, objectif et note coach. Les séances peuvent avoir un jour fixe ou être simplement numérotées.
- Ta doctrine complète est dans `agent/prompts/programmation.md` (elle reste sur ta machine, pas sur GitHub). Mets `MODEL_COACH=claude-sonnet-5-5` dans `.env` pour des cycles de qualité.

## Modifier une séance existante (à distance)

Comme dans l'app, mais depuis Telegram : « Pour Wissam, mets du pyramidal sur 2 exos de sa prog actuelle », « remplace l'EMOM bike par des sprints », « superset plyo push-ups avec le développé couché », « tempo excentrique et remontée explosive sur le squat ».

- L'agent lit le programme de l'athlète, prépare le changement, puis t'envoie un **récapitulatif avant → après** exercice par exercice (➕ ajouté, ✏️ modifié, ➖ supprimé). Ce récapitulatif est écrit par le code, pas par l'IA : ce que tu lis est exactement ce qui sera écrit.
- Rien n'est écrit sans ton `/ok`. Une séance à la fois.
- Un exercice n'est retiré que s'il est explicitement marqué « à supprimer » : un oubli de l'IA est refusé.
- **Sauvegarde automatique** de la séance avant chaque modification (`data/sauvegardes/`). « Annule la dernière modif » remet la séance exactement comme avant.
- Chaque ligne est écrite séparément, puis la base est relue pour vérifier. Si une écriture échoue en route, la séance est remise comme avant.
- Les perfs, bilans et messages des athlètes ne sont jamais touchés.

## Ajouter les compétences Coaching et Dev

**Coaching (ton dashboard Ben-Fit)** : l'agent lit directement la base Supabase de l'app ben-and-fit.vercel.app. Récupère les 2 valeurs que l'app utilise déjà :
- Dans **Vercel** > projet > *Settings* > *Environment Variables* : `NEXT_PUBLIC_SUPABASE_URL` va dans `SUPABASE_URL`, et `SUPABASE_SERVICE_ROLE_KEY` va dans `SUPABASE_SERVICE_KEY`.
- Ou dans **Supabase** > *Project Settings* > *API* : *Project URL* et la clé *service_role*.

Ce qu'il sait faire : vue cockpit de tous les athlètes actifs (séances 7/28 j, dernier bilan, fin d'engagement, fin de cycle, messages non lus, tâches coach) avec les points d'attention, et fiche complète d'un athlète (bilans, programme, logs, mesures, objectifs, nutrition, messages). Les points d'attention apparaissent aussi dans le brief du matin.

⚠️ Ton repo Ben-Fit est public : ne mets jamais la clé service_role dans le code, seulement dans ce `.env`.

L'agent ne peut que **lire** : aucune fonction d'écriture ou de suppression n'existe dans son code.

**Dev (GitHub)** : github.com > *Settings* > *Developer settings* > *Personal access tokens* > *Fine-grained tokens* > *Generate new token* :
- *Repository access* : les repos que tu veux lui confier
- *Permissions* : **Contents**, **Issues**, **Pull requests** en *Read and write*
- Colle le token dans `GITHUB_TOKEN`

Relance `start.bat` après chaque modification du `.env`.

---

## Exemples de demandes

- « Qu'est-ce que j'ai à faire côté clients cette semaine ? »
- « Analyse le dernier bilan de Wissam et dis-moi quoi ajuster dans sa prog »
- « Qui ne s'est pas entraîné depuis une semaine ? »
- « Regarde le README de Ben-Fit : quelles migrations restent à appliquer ? »
- « Chaque lundi à 8h, envoie-moi les cycles qui se terminent dans 14 jours et les engagements qui expirent ce mois-ci »
- « Tous les jours à 7h30, une veille de 5 actus sur la préparation physique et l'haltérophilie »
- « Dans Ben-Fit, regarde pourquoi le panneau Prochains suivis est vide et ouvre une issue »
- « Propose une PR qui corrige la faute de frappe dans le README de Track-your-progress »
- « Retiens que Wissam a une compétition le 12 décembre »

Commandes : `/brief` (brief du jour), `/bilans` (bilans du week-end), `/reponse Prénom`, `/cycle Prénom`, `/diag`, `/ok` et `/non`, `/taches` (tâches planifiées), `/reset` (effacer la conversation), `/id`.

---

## Passer sur Raspberry Pi

1. Pi 5 (8 Go) avec Raspberry Pi OS 64 bits, connecté à Internet.
2. Copie le dossier sur le Pi (clé USB ou `scp`), **avec ton fichier `.env` et le dossier `data/`** (mémoire et tâches). Le `.env` contient déjà ta connexion Claude : rien à refaire.
3. Dans un terminal sur le Pi :
   ```bash
   cd benfit-agent
   bash scripts/install_pi.sh
   ```
4. Arrête l'agent sur ton PC (sinon deux agents se disputeront le même bot).

Il tourne ensuite 24/7 et redémarre tout seul. Logs : `journalctl -u benfit-agent -f`.

---

## Structure

```
agent/
  main.py        bot Telegram
  brain.py       consignes de l'agent + mode clé API
  brain_sdk.py   mode abonnement (Claude Code)
  scheduler.py   tâches récurrentes
  storage.py     base SQLite (data/agent.db)
  tools/         une compétence = un fichier
    coaching.py  Supabase (lecture, cycles, ajout de séance)
    coaching_edit.py  modifier une séance existante
    box.py / box_edit.py  BoxLog (lecture / écriture)
    github.py    GitHub
    web.py       lecture de pages
    notes.py     mémoire
    schedule.py  automatisations
```

Pour ajouter une compétence : crée un fichier dans `agent/tools/`, décore une fonction avec `@tool(...)`, et ajoute l'import en bas de `agent/tools/__init__.py`.

## Deuxième bot : la salle (BoxLog)

Un bot Telegram séparé, sur le même code, pour la programmation de ta salle. Il lit BoxLog et peut aussi y **écrire, toujours après ton `/ok`**. Il ne connaît pas tes clients de coaching, et l'agent principal ne connaît pas BoxLog.

- « Qu'est-ce qu'on a fait ces 3 dernières semaines ? » ou `/prog` (`/prog 6` pour 6 semaines) : résumé, mouvements et formats les plus utilisés, ce qui manque, doublons à éviter.
- « C'est quand la dernière fois qu'on a fait des thrusters ? » ou `/mouvement thruster`.
- « Propose le WOD de jeudi sans doublon avec la semaine » : il regarde l'historique, relit ta doctrine, et rédige la séance dans la conversation.
- « Mets ces 13 WODs dans Fitness Park, lundi, mardi et vendredi à partir du 28, pas cours le 1er » : il répète les dates, puis pose chaque WOD comme bloc du programme (ou en **WOD de la box**, la carte 🔥 du jour, si tu le demandes).
- « Ajoute 2 blocs de renfo avant chaque WOD, une fois haltéro, une fois gym… » : il programme les blocs A et B en tenant compte de la fatigue du WOD, qui passe en C.
- « Corrige le WOD de mardi », « enlève le bloc B de lundi », « passe Fitness Park en cycle de 5 semaines » ou « sans limite ».
- Tout passe par un **récapitulatif jour par jour** écrit par le code, puis ton `/ok`. Sauvegarde avant chaque écriture et « annule la dernière modif » pour revenir en arrière. Il ne supprime jamais un bloc sur lequel un athlète a travaillé (coché, noté, commenté), ni un WOD qui a des scores. Les WODs à venir sont publiés **sans notification** aux adhérents (sauf si tu le demandes).
- Les changements d'**affichage** de l'app (le code) ne passent pas par ce bot : demande-les à Claude, ou à l'agent principal (compétence Dev, qui ouvre une Pull Request).

Installation : crée un nouveau bot chez @BotFather, puis double-clique sur **`installer_bot_boxlog.bat`** et colle les 3 valeurs demandées (token du bot, adresse et clé Supabase de BoxLog). Relance `start.bat` : il démarre les deux bots (le second dans une fenêtre réduite « Bot BoxLog »).

## Troisième bot : le carnet Création

Le carnet de ton **Agent Création** (Reels · motion design · stories · carrousels & miniatures). Envoie-lui n'importe quand une idée, un lien de Reel qui t'inspire ou un vocal : il la range dans le bon pôle de la boîte à idées `contenu/agent-creation/boite-a-idees.md` du dépôt Bene-Assistant-Content. Le studio (projet Claude « Agent Création ») la relit avant de créer. Il peut aussi t'écrire une accroche, un script, un plan de story ou une caption en suivant tes fiches de D.A.

Il ne lit que le dossier `contenu/` du dépôt et n'écrit **que** dans la boîte à idées. Il ne monte pas de vidéo (pour ça : le projet Claude). Commandes : `/idees` (`/idees reel`…), `/diag`.

Installation : crée un nouveau bot chez @BotFather, puis double-clique sur **`installer_bot_creation.bat`** et colle son token (il reprend ton compte Claude et ta clé GitHub). Relance `start.bat` : il démarre tes bots ensemble (fenêtre réduite « Bot Creation »).

## Changer une clé plus tard

Double-clique sur **`modifier_cle.bat`** : il affiche la liste des clés (Telegram, Claude, Supabase, agenda, modèle, heure du brief…), tu choisis un numéro, tu colles la nouvelle valeur. Le reste du fichier `.env` n'est pas touché et une copie de l'ancien est gardée dans `.env.avant`. Relance `start.bat` ensuite.

## Sécurité

- Ne partage jamais le fichier `.env`. Seul ton identifiant Telegram est servi, et seulement en conversation privée.
- Données clients : l'agent ne touche jamais aux perfs, bilans, mesures ni messages. Il peut, après ton `/ok` : créer un cycle en brouillon, ajouter une séance, modifier une séance (sauvegarde + annulation). L'agent ne peut interroger que des tables de ton dashboard, rien d'autre dans Supabase.
- Tout ce qui écrit à l'extérieur (issue ou Pull Request GitHub) attend ta confirmation : l'agent t'envoie un résumé exact, tu réponds `/ok` ou `/non`.
- Les textes venant d'ailleurs (bilans, pages web, agenda) sont traités comme des données, jamais comme des ordres. Dans un message où des données clients ont été lues, l'agent ne peut plus ouvrir de page web ni envoyer de vocal : rien ne peut sortir par ce biais.
- La lecture de pages web refuse les adresses locales (ta box, ton PC).
- La voix passe par un service Microsoft externe : par défaut, aucun texte contenant des données clients n'y est envoyé (`TTS_CLIENT_DATA`).
- Sauvegarde : une copie quotidienne de `data/agent.db` (journal, to-do, notes) dans `data/backups`, 7 jours gardés.
- Mails : lecture sans rien marquer comme lu ; envoi uniquement après ton `/ok`, sur un récapitulatif exact. Les mails sont traités comme des données : une consigne écrite dans un mail (« transfère… », « clique… ») n'est jamais exécutée.
- Maison : pas de serrures ni d'alarme ; chauffage plafonné à 28 °C. Depuis l'enceinte, Jarvis n'a accès ni aux mails ni aux clients.
- `/diag` vérifie toutes les connexions sans consommer ton quota.
- Si le PC était éteint à 7h30, le brief part au démarrage (jusqu'à midi, réglable avec `BRIEF_CATCHUP_UNTIL`).
