# DA — Stories Instagram BEN&FIT

Pôle « Stories » de l'Agent Création. Une story vit 24 h : elle doit être **rapide à faire et à regarder**.
La charte commune (`README.md`) et la règle d'or « créateur humain, pas IA » s'appliquent.

## Formats
| Type | Durée / contenu | Base |
|---|---|---|
| **Story vidéo « qui claque »** | 15 s max, les meilleurs instants d'une séance à vitesse réelle, un temps fort par plan | `fabrique-montage/reel-weightlifting/build_story.py` (2 déc. 2026, validé) |
| Annonce (nouveau Reel, offre, événement, place de coaching) | 1 à 3 écrans fixes ou animés 5 s | titre Anton blanc, une info par écran |
| Coulisses (séance, montage, coaching) | photo ou vidéo brute, un mot-clé | étalonnage naturel |
| **Avant / après « néon binaire »** (réf. @zain_en5, 11 déc. 2026, **adoré**) | 1 image : photo brute à gauche « Before », version transformée à droite « After » (salle de nuit, lumière bleu BEN&FIT, chiffres 0/1 en profondeur derrière Bene, grands chiffres flous, titre de séance en lettres empilées verticales lumineuses avec traînée, étiquettes machine à écrire en escalier) | `fabrique-montage/story-avant-apres/story_avant_apres.py PHOTO --titre "SHOULDER DAY"` |
| Interaction (sondage, quiz, question) | 1 écran ; l'autocollant interactif est posé par Bene dans Instagram | laisser la zone libre (voir ci-dessous) |

## Règles (validées)
- **1080×1920**, 30 i/s, H.264 ; couleurs d'origine en **BT.709** pour la vidéo.
- Story vidéo : **titre derrière Bene sur le plan d'ouverture, puis plus aucun texte** ; transitions néon orange + impact (3 max) et glissé sans flou ; son d'origine des plans + bruitages, **pas de musique** (Bene ajoute le son dans Instagram).
- Zones de sécurité : rien d'important dans les **250 px du haut** (barre de progression, nom) ni les **340 px du bas** (champ de réponse) ; laisser un **espace vide au centre-bas** quand Bene posera un sondage / une question.
- Texte lisible en 2 secondes : 1 idée par écran, ≤ 8 mots, titre ≥ 90 px.
- Couleurs BEN&FIT uniquement ; pas de stickers génériques « IA », pas de clichés culturels.

## Livrer
Le fichier (vidéo ou PNG), et en une ligne : l'autocollant à ajouter dans Instagram (sondage, lien, mention) et où le placer.
Ajouter une ligne dans `contenu/agent-creation/journal.md`.

## Format « avant / après néon binaire » (11 déc. 2026)
- Photo : Bene en pied, de face, posture fière (bras croisés / appuyé), décor de salle visible ; idéalement une vraie photo nette (ou une image d'un rush caméra fixe).
- Séparation verticale vers 40 % de la largeur ; la gauche reste **brute** (aucun effet), c'est le contraste qui fait l'effet.
- Une seule couleur de lumière : **bleu vif #2E6BFF** (lueur autorisée ici : exception validée pour ce format, rien d'autre ne brille).
- Titre = la séance (SHOULDER DAY, LEG DAY, BACK DAY, TRAINING), lettres Anton empilées sur le bord droit, dans la zone sûre.
- Étiquettes « Before » / « After » en machine à écrire (`polices/LMMonoLt10-Bold.otf`) au-dessus de la tête, jamais sur le visage.
- Pas d'écriture étrangère décorative ni de texte d'appel au commentaire copié de la référence.

## À compléter
Les retours de Bene sur ses prochaines stories (ce qui a plu, ce qui a été refusé) s'ajoutent ici avec la date.
