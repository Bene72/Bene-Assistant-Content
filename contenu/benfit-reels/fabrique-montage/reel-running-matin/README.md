# Reel #14 « MORNING RUN » — running du matin (6 déc. 2026)

Source : `VID_20261206_040024_283_bsl.mp4` (60,3 s, 60 i/s, **déjà monté par Bene**, envoyé dans le chat). Résultat : 61 s.

## Ce qui a été fait
- **Ses plans et ses coupes gardés** : lit → bord du lit (eau, il se lève) → lacets en contre-plongée → échauffement dans la rue → parc → selfie en courant + feuilles.
- **Transitions sur chaque coupe** : néon orange + whoosh + impact sur les 3 gros changements (chambre → dehors, rue → parc, parc → selfie) ; glissé rapide + whoosh sur les 2 autres.
- **4 motion designs** (demande : 3 à 4) :
  1. Titre « MORNING / RUN » en Anton **marine** sur le mur blanc de la chambre (`fx_derriere`, 0,15–3 s).
  2. Lignes de concentration manga + bulle « GO ! » quand il se lève d'un bond (`fx_manga_lignes` + `fx_manga_bulle`, 19,85 s).
  3. Texte écho « WARM UP » marine derrière lui pendant l'échauffement (`fx_texte_echo`, nouvelle option `color`, 30 s).
  4. Contour sticker blanc, bras ouverts (`fx_decoupe`, sans gribouillis ni note, 38,2 s).
- **Incrustations** : mots-clés Anton marine HYDRATATION (quand il boit) et C'EST PARTI (dans le ciel du parc) ; **vrai ralenti 0,5** (images 60 i/s) quand il passe devant la caméra dans le parc.
- Couleurs d'origine BT.709, aucun zoom. Son d'origine, chaque plan ramené au même niveau, -14 LUFS, pas de musique.

## Commandes
`python build_running.py plan` → `python build_running.py stills 2.2 31.5 …` → `python build_running.py` (≈ 20 min sur 2 cœurs).
`python thumb_running.py` (miniature : selfie à 51,6 s, titre en bas sur la veste).
Variables : `SRC`, `WORK`. Prérequis : pycairo, onnxruntime, `~/.u2net/u2net_human_seg.onnx`, polices de `contenu/polices/`.

## À retenir
- Ciel gris / mur blanc : textes en **marine**, le blanc ne se lit pas.
- Rush en 60 i/s : les plans sont lus au fil de l'eau (`stream`), un plan de 16 s ne tient pas en mémoire.
