# DA — Reels d'entraînement (dynamiques)

Vidéos de séances, sans discours explicatif. Prompt prêt à l'emploi : [`contenu/benfit-reels/prompt-reel-entrainement.md`](../benfit-reels/prompt-reel-entrainement.md).

## L'essentiel
- **Rythme** : plans courts (0,5–2 s), temps morts coupés (installation, repos), ralenti sur un mouvement clé ou la fin d'une rep difficile, punch-in rapides. Pas d'effets gadgets.
- **Étalonnage** : naturel, comme les Reels face caméra.
- **Son** : son ambiant des rushs (barre, impacts, souffle) nettoyé à -14 LUFS, quelques whooshs discrets ; **pas de musique** (ajoutée dans Edits).
- **Accroche** (2 premières secondes) : le plan le plus impressionnant + titre court en Anton (« J'AI TESTÉ LE BLOC DE … »).
- **Textes** : courts, en chips bleus `#2E6BFF` : « BACK SQUAT · 5×3 · 100 kg ».
- **Durée** : 20 à 35 s.

## Collaborations (co-branding)
- « BEN&FIT × [partenaire] » avec les deux logos en intro (< 1 s) et sur la carte de fin ; discret le reste du temps (petit, coin haut, opacité réduite), jamais sur un mouvement.
- Carte de fin : « Tu veux tester ce bloc ? » + CTA + mention du compte partenaire.
- 1re collab : **Apocalypse Training** (bloc test, nov. 2026) — logo des 4 cavaliers dans `contenu/logos/`.


## Retours validés (26 nov. 2026, Reel séance × Apocalypse)
- **Pas de barre de progression** en haut de l'écran (« vraiment moche »).
- **Qualité max** : pas de zoom au-delà de ~1,45× (image molle), agrandissement Lanczos, export CRF 10. « Pas de rendu chelou. »
- Garder les **moments de discussion / complicité** (répliques avec leur son), pas de sous-titres sur ce format.
- Séance longue OK : ~1 min à 1 min 20.

## ⚠️ Leçon du 27 nov. 2026 : le montage de Bene (réf.) bat le mien
Bene a remonté la séance × Apocalypse lui-même (96 s) et l'a trouvée « beaucoup mieux » ; la mienne faisait « montage flou,
cuts bizarres ». Son montage, à reproduire **par défaut** sur les Reels de séance :
- **Plans longs, vitesse réelle** : on voit la **répétition entière** (de la prise de barre au verrouillage), ~15 coupes en 96 s
  (≈ un plan toutes les 5–7 s). Pas de micro-plans de 1–2 s.
- **Coupes franches entre deux répétitions**, jamais au milieu d'un mouvement. Ordre chronologique de la séance.
- **Aucun ralenti en rampe, aucun zoom animé / punch-in, aucun flash, aucun flou de transition** sur ce format :
  l'image d'origine, nette, plein cadre (zoom 1,0).
- Garder les moments humains en entier (selfie « sponsorisé par Apocalypse », l'ami qui rigole).
- Les effets (bibliothèque) se gardent pour **1 ou 2 temps forts** maximum, et seulement s'il les demande.
- Transitions validées pour le côté vlog : **néon orange** (filet de lumière qui balaie) + bruitages (whoosh, impact), **3 max** — Bene adore, on garde (27 nov.). L'orange reste **interdit sur les titres et textes** (c'est ça qu'il n'aimait pas).
- **Jamais de repères / titres de chapitres** sur ses vidéos de séance (« je trouve ça horrible »), ni de texte s'il ne le demande pas.

## Sound design (demande de Bene, 9 déc. 2026) — **par défaut sur les Reels d'entraînement et les vlogs**
Bene veut du **sound design en plus du motion design**. Ce n'est pas de la musique (il ajoute toujours son son tendance sur Insta) : ce sont des bruitages qui donnent du relief.
- **Chaque motion design a son son** : texte qui arrive = whoosh court ou « swipe » ; carte / bloc qui s'ouvre = clic ou « pop » sec ; texte écho = léger « tchk » répété ; sticker / contour = « snap » ; compte-tours (RPE) = montée de régime moteur ; effets manga = impact sec.
- **Transitions** : whoosh à chaque coupe de lieu, impact grave sur les néons (déjà validé).
- **Entraînement** : renforcer les vrais sons du rush sur les temps forts (barre qui retombe, disques, souffle, corde, pas de course) plutôt que d'inventer ; « hit » grave sur la répétition clé ; ralenti = son étiré plus grave.
- **Vlog** : ambiances discrètes (rue, réveil, porte, café…) sous les plans qui en manquent, toujours sous la voix ou le son du plan.
- **Dosage** : bruitages 8–12 dB sous la voix / le son principal, jamais par-dessus une parole, rien de « cartoon » ; le tout reste à -14 LUFS.
- Outils : `whoosh`, `impact` (`reel-weightlifting/build_weightlifting.py`) ; sons générés en code ou banques libres de droits uniquement.


## Style « PUSH DAY » (vu le 10 déc. 2026, adoré : « trop stylé »)
- Titre de séance **gravé sur le mur derrière lui** (`fx_titre_mur`), immobile, arrive sur une coupe, gris clair.
- **Transitions par passage devant l'objectif** (main, corps, poids collé à la caméra) à la place des néons sur certaines coupes :
  à prévoir **au tournage** (bouchon de fin de plan / début du suivant) ; `tr_passage` en secours.
- Gros plans de matériel (disque, haltère au sol, main qui serre la barre) intercalés entre les plans larges.

- **Double / clones en canon** (demandé le 10 déc. 2026) : 2 copies nettes de lui à gauche et à droite qui font le même mouvement avec un léger retard (`fx_double`). Au tournage : caméra fixe et **2–3 s de plan vide** avant ou après la série (sert de plaque).


## Style « simple et efficace » (modèles CapCut, ajouté aux préférences le 11 déc. 2026)
Réf. : modèles CapCut de @Hạ Nguyễn (18 s) et @XARN (15 s, 8 plans), envoyés en captures d'écran. Bene : « j'aime bien ce genre de montage, simples et efficaces ».
- **Ambiance sombre, cinéma** : salle peu éclairée, noirs profonds, couleurs désaturées, contre-jours (néons, spots). Étalonnage : baisser les ombres, désaturer un peu, rien de « poussé ».
- **Plans courts coupés sur le rythme** : 1,3 à 2,5 s par plan, une seule action par plan (un tirage, une curl, une squat), cadrages variés (large, profil, contre-plongée, dos).
- **Mots sur fond noir entre les plans** (modèle Hạ Nguyễn) : écran noir, un mot à la fois en gros texte blanc (Anton), calé sur la voix ou le son, le dernier mot du groupe avec un léger écho ; ~2 s de texte ↔ ~2 s de plan. Textes : ses propres mots ou une phrase courte à lui, jamais les paroles d'une chanson (droits).
- **Écran partagé haut / bas** pour l'ouverture (2 plans en même temps), puis plein écran.
- **Fondu au noir** en entrée et en sortie ; une transition floue au maximum ; le reste en coupes sèches.
- **Pas de motion design chargé** : pas de cartes, compteurs, stickers, néons dans ce format. Court : 15–20 s.
- **Préféré par Bene** (11 déc. : « je préfère carrément ce style de production ») : le proposer en premier pour les Reels de séance ; 20–25 s, chaque exercice clé avec 2–3 reps entières (3–4 s), pas que de l'haltéro.
- Quand l'utiliser : Reel « ambiance » de séance, teaser, story. Les formats plus riches (néons, compte-tours, manga, clones) restent pour les Reels de séance longs.

- **Têtes des inconnus floutées** (demandé le 11 déc. 2026) : sur les plans de salle où des gens passent au fond, flouter leur tête (`effets/floutage.py`) ; Bene et ses partenaires restent nets.

- Pas de **numéros de rep / décompte** à l'écran sur ses Reels de séance (retiré à sa demande le 11 déc. 2026) ; le contour sticker au sommet de la rep, oui.

## Méthode de rendu (demande de Bene, 14 déc. 2026) — vaut pour tous les Reels
1. **Brouillon d'abord** : tout le montage (coupes, angles, cartes, sous-titres, animations, son) en rendu rapide 720p `preset veryfast` CRF ~23 → envoyé pour validation en quelques minutes.
2. **Un seul rendu final** en qualité max (1080×1920, CRF 12, preset slow) après validation, en **une seule passe** : ne plus enchaîner « coupes → cartes → sous-titres » en 3 réencodages.
Les effets de détourage restent (il les aime) ; seulement les calculer une fois et réutiliser les masques entre brouillon et final.
