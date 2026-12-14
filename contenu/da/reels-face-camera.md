# DA — Reels face caméra (v2 « naturelle »)

**Référence complète : [`contenu/benfit-reels/design-system-v2.md`](../benfit-reels/design-system-v2.md)** (validée le 16 nov. 2026).
Méthode de montage : `contenu/methodes-claude/monteur-reels-benfit.md` · scripts : `contenu/benfit-reels/fabrique-montage/` (modèle le plus récent : `reel-cardio-muscle/`).

## L'essentiel
- **Étalonnage naturel** : correction légère + grain léger. Jamais saturé, jamais de halo.
- **Sous-titres** : Coda ExtraBold blanc, bords bleus, mots-clés dans un bloc `#2E6BFF`, 2 lignes max, calés au mot. On ne reformule jamais ce que dit Bene (seulement l'orthographe).
- **Accroche** en typographie animée dans les 3 premières secondes. **Carte de fin** : question + CTA commentaire.
- **3 à 5 moments graphiques forts**, un seul élément à l'écran à la fois, en variant les formats.
- **Son** : voix -14 LUFS, quelques bruitages, **pas de musique** (Bene ajoute un son tendance dans Edits : instrumental calme, volume 10-15 %).
- **Export** : 1080×1920, 30 fps, H.264 + AAC, qualité max. > 400 Mo → envoyer en 2 morceaux (`split`), sans réencoder, + commande cmd `copy /b fichier.part1 + fichier.part2 fichier.mp4`.

## Formats d'illustration (choisis au montage, passage par passage)
| Moment du discours | Format |
|---|---|
| chiffre, progression | chiffres empilés (Anton) ou **carte de barres bleues** (Bene l'adore) |
| méthode, planning | **carte interface en verre dépoli** : agenda, checklist qui se coche, fiche de séance |
| mouvement concret | vraie vidéo en encart ou **polaroid** (légende Permanent Marker) |
| comparaison A ≠ B | carte à deux colonnes |
| moment drôle | **sticker GIF** de `contenu/bibliotheque/` (jamais de personnage de film/animé, ni filigrane) |
| phrase forte | **mot géant** (une fois par Reel) ou punch-in |
| changement de partie | tag de chapitre « 02 · LA GESTION » souligné au feutre, ou **liste focus** |
| règles, étapes à suivre | **interrupteurs** qui s'allument un par un |
| résultat chiffré | **carte preuve** (chiffre qui compte), **graphe en verre**, **pastilles épaule** (avant / après) |
| liste annoncée (« 3 erreurs ») | **cartes en éventail** |
| LE mot-clé du Reel | **match-cut** (pages de texte, mot fixe au centre) ou **texte derrière** Bene, 1 fois max |
| mythe, idée reçue | **carte barrée** au feutre |
| exercice, app à montrer | **démo haut / Bene bas** ou **téléphone** qui lit la vidéo |
| nutrition, planning | **anneau macros**, **calendrier** à spirale |
| moment perso / drôle | **contour découpé** façon sticker + gribouillis |
| question d'un client, problème posé | **message qui s'écrit** (DM) |
| phrase choc | **mot à mot géant** (un mot à la fois) |
| fin avec mot-clé à commenter | **CTA « COMMENTE « PROGRAMME » »** |
| tournage caméra à la main (course, salle) | **cadrage visage** (face lock) + transitions **swipe** |

Effets « verre » prêts à l'emploi : `contenu/benfit-reels/fabrique-montage/effets/` (catalogue, aperçus, code).

## Validé / aimé
- **L'angle suit son regard** (2 caméras, 14 déc. 2026) : il regarde la caméra de face → plan de face ; il regarde le téléphone → plan de profil. Détection YuNet, 1 s minimum par angle, changement calé entre deux mots (`reel-qualites-en-meme-temps/regard.py`).
- **Mots-clés incrustés derrière lui** : 1 à 2 par Reel en plus du titre sur le mur (« PRIORITÉS », « DU TEMPS »).
- Reel « 4 qualités » v2 : motion design + GIFs drôles.
- Cartes interface (réf. Théo Parisi, Project Orange), typographie mixte gras + *italique serif*.
- Titre qui s'enflamme puis redevient net (réf. pierre_lesr), encart vidéo flottant sur le buste (réf. amaury.bodin).
- Effets de corbinsylk et justyn.ai (19 nov. 2026) : Bene veut que Claude sache tous les faire → 24 effets et outils recolorés BEN&FIT dans `fabrique-montage/effets/` (catalogue dans son README, liste de ceux qui restent à apprendre).

## Refusé
- **Mot géant isolé derrière lui et titre gravé sur le mur** (Reel #20 v2, 14 déc. 2026) : « ça fait un peu fond vert ». Seule incrustation gardée : **la liste de mots qui s'allument en marine quand il les dit puis s'éteignent en blanc** (voir `benfit-reels/prompt-reel-face-camera.md`).
- **Captions avec liste numérotée 01 / 02 / 03** : « ça fait GPT » → texte écrit comme il parle.
- **Cartes en verre dépoli + interrupteurs façon iPhone** (Reel #20, 14 déc. 2026) : « on dirait les premières vidéos », trop « IA ». À la place : **mots en Anton marine incrustés derrière lui** (texte derrière, qui s'allume / s'éteint), **aplats marine nets** (sans flou ni ombre), compte-tours et titre sur le mur gardés.
- Le tout premier Reel (« Tu peux être fort… ») : trop « IA ».
- Look coloré/solaire poussé de la v1, volets bleus plein écran, jauges, barres de progression, écrans partagés type tableau de bord.
- Sous-titres jaunes (ressortent mal sur le t-shirt vert).
