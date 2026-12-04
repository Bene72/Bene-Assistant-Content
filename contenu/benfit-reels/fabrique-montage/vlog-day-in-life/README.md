# Reel #13 « A DAY IN MY LIFE » — vlog de coach (3 déc. 2026)

Source : `VID_20261203_074639_175_bsl.mp4` (48,6 s, **déjà monté par Bene**, envoyé dans le chat). Résultat : 48,5 s.

## Ce qui a été fait
- **Ses moments et ses coupes gardés** (22 plans, repérés image par image). Seul changement : le début remis dans l'ordre
  de la journée → cuisine, cuisine, cafetière, pont, quai, salle (au lieu de cuisine → pont → cuisine → café → quai).
- **Transitions sur chaque coupe** : néon orange + whoosh + impact sur les 3 gros changements (maison → dehors,
  dehors → salle, salle → bureau) ; glissé rapide (0,4 s, sens alterné) + whoosh partout ailleurs. Pas de flou, pas de flash.
- **Titre** « A DAY IN / MY LIFE » derrière Bene (`effets.fx_derriere`, Anton blanc, 0–2,25 s). Le mur de la cuisine est
  blanc → **ombre douce marine profond** sous les lettres. En 2 lignes larges : en 3 lignes, Bene cachait tout « LIFE ».
- **Mots-clés animés** (choix de Bene : « titre + mots-clés »), Anton blanc + ombre douce, qui montent depuis une ligne
  invisible puis s'effacent (pas de rebond) : CAFÉ · EN ROUTE · MA SÉANCE · DÉBRIEF · COACHING (derrière Bene, son bras levé passe devant).
- Couleurs d'origine BT.709, vitesse réelle, aucun zoom. Son d'origine, chaque plan ramené au même niveau
  (sans remonter de plus de +12 dB les plans presque muets), -14 LUFS, pas de musique.
- Export 1080×1920, 30 i/s, CRF 12 preset slow, AAC 320k.

## Commandes
`python build_vlog.py plan` (liste des plans) → `python build_vlog.py stills 0.5 4.73 …` (images de contrôle) → `python build_vlog.py` (vidéo, ≈ 15 min sur 2 cœurs).
`python thumb_vlog.py` et `LOGO=1 python thumb_vlog.py` (miniature : réception d'arraché à 16,3 s, titre en bas).
Variables : `SRC` (vidéo de Bene), `WORK` (sortie). Prérequis : pycairo, onnxruntime, modèle `~/.u2net/u2net_human_seg.onnx`, polices de `contenu/polices/`.

## À retenir pour la prochaine fois
- Texte « derrière moi » sur un mur blanc : ajouter l'ombre douce, sinon illisible.
- Le personnage au centre cache les mots courts : préférer des lignes larges (≈ 1000 px).

## Miniature v2 (3 déc.) — `thumb_selfie.py` — version retenue, SANS logo
Selfie casque de Bene à la salle (t-shirt kawaii) : titre penché « A DAY IN » (Anton blanc bord marine) + sticker **rose**
« MY LIFE » (#F24F9A, le rose du t-shirt, demandé par Bene à la place du bleu), petites étoiles blanc / rose clair, traits de vitesse.
Photo d'origine, rien d'inventé. `PHOTO=… python thumb_selfie.py`.
❌ 1re version avec une étiquette japonaise « コーチの一日 » : refusée, « ça fait grave cliché » → **jamais d'écriture japonaise**.

## v2 (4 déc.) — 4 motion designs ajoutés (demande de Bene)
- 7,85 s, selfie : « MA SÉANCE » change de police à chaque temps (`fx_police`, pas derrière, y=1640) → remplace le mot-clé.
- 10,3 s, 1er arraché : contour sticker blanc + gribouillis + « arraché » au feutre (`fx_decoupe`).
- 34,15 s, Thomas (« RPE de dureté ? … 8-9 », audio un peu flou) : cadran RPE qui monte et affiche **8-9/10**
  (`fx_cadran(..., affiche="8-9/10")`, nouveau paramètre) → remplace DÉBRIEF.
- 46,05 s, coaching visio : « pronosupination » (ses mots) au feutre marine + flèche vers son bras (le mur est clair → marine, pas blanc).
Liste `MOTION` dans `build_vlog.py`.

## v3 (4 déc.) — retours de Bene
- ✅ **Gardé et aimé** : le contour « sticker » de l'arraché (`fx_decoupe`).
- ❌ Police qui change (« MA SÉANCE ») et note au feutre « pronosupination » : **« ça fait un peu trop IA »**.
- Remplacés par des **effets manga** (il les a proposés) : lignes de concentration blanches + bulle explosion « MA SÉANCE »
  (selfie, `fx_manga_lignes` + `fx_manga_bulle`) ; case de manga encrée N&B avec trame de points et lignes noires vers
  son poing (coaching visio, `fx_manga_encre` + `fx_manga_lignes`, 0,9 s, entrée/sortie franches).
- Difficulté / RPE → **compte-tours de voiture de sport** (demande : « compteur de tours » façon Supra MK4) : cadran noir,
  chiffres blancs, zone rouge 8-10, aiguille rouge-orangé qui rebondit au rupteur, écran « 8-9/10 » (`fx_compteur`).
  Aucun logo ni nom de marque dessiné.
