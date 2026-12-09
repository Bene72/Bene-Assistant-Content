# DA — Motion design BEN&FIT

Pôle « Motion » de l'Agent Création : animer une idée, un chiffre, un titre ou un logo, et **apprendre les effets** que Bene voit chez d'autres créateurs.
La charte commune (`README.md`) et la règle d'or « créateur humain, pas IA » s'appliquent.

## Où sont les outils
- **Catalogue d'effets** (verre, gestes, CapCut, manga, compte-tours…) : `contenu/benfit-reels/fabrique-montage/effets/README.md` + `effets.py`. Toujours y chercher avant de créer un effet.
- **Intro logo animée** (5 s, style clip de rap, sorties .mov transparent / .webm / fond vert) : `fabrique-montage/logo-anim/logo_anim.py`.
- **Effets gestes** (carrousel au doigt, claquement, mur au clap, tornade) : `fabrique-montage/reel-canape/` et `da/reels-effets-gestes.md`.
- **3D** (athlète, mouvement d'haltéro) : `contenu/benfit-3d/` et `da/animations-3d.md`.

## Ce que Bene aime (validé)
- **Difficulté / RPE = compte-tours de voiture de sport** façon Toyota Supra MK4 (`fx_compteur`, déc. 2026), jamais une jauge de tableau de bord.
- **Texte derrière lui** (titre ou mot géant que Bene traverse) : `fx_derriere`, `fx_texte_echo` — utilisé sur #12 et #13.
- **Sticker découpé** (contour blanc autour de Bene) sur un geste fort : aimé sur l'arraché du vlog (déc. 2026).
- **Effets manga** (lignes de concentration, bulle explosion, case encrée) : porte ouverte depuis déc. 2026, ≤ 1 s, sur un temps fort.
- **Transitions néon orange + bruitage** dans les Reels de séance : 3 max (seule exception à « pas d'orange »).
- **Motion + GIFs au service de l'explication** (Reel #4 « Les 4 qualités », adoré).

## Ce qu'il refuse
- Police qui change à chaque temps (`fx_police`), notes au feutre gadget : « trop IA » (déc. 2026).
- Halos, lueurs, particules, contours néon colorés, dégradés, éclairs / statues « épiques », rebond sur chaque élément.
- Écriture japonaise ou clichés culturels décoratifs (« cliché raciste », déc. 2026).
- Barre de progression, zooms animés > 1,45×, ralentis en rampe dans les Reels de séance.

## Règles de dosage
- **Un seul effet à l'écran à la fois**, 3 à 5 moments forts par Reel, en variant ; un effet doit expliquer ou souligner, sinon on l'enlève.
- Jamais sur le visage ; laisser la zone des sous-titres libre.
- Couleurs : marine `#0A206B`, bleu vif `#2E6BFF`, blanc (+ `#030A1A`, `#8CB8FF`). Polices : Anton (chiffres, titres), Coda (textes), Permanent Marker (rare).
- Entrées / sorties sans rebond (`eo` / `eio`), courtes (≈ 0,3 s).

## Apprendre un effet (quand Bene envoie un Reel d'un autre créateur)
1. Découper la vidéo image par image (ffmpeg, planche de vignettes) pour comprendre l'effet.
2. Vérifier qu'il n'existe pas déjà dans le catalogue (sinon le noter comme doublon).
3. Le coder dans `effets.py`, recoloré BEN&FIT, tester sur un rush, ajouter l'aperçu dans `effets/apercus/`.
4. Ajouter la ligne au catalogue (`effets/README.md`) avec « quand l'utiliser », une ligne dans `agent-creation/journal.md`, et mettre à jour cette fiche si ça change une règle.
5. Ce qui ne peut pas se faire ici (IA vidéo, suivi des mains…) va dans « Vus mais pas encore reproduits » du catalogue.

## Sound design (demande de Bene, 9 déc. 2026) — **par défaut sur les Reels d'entraînement et les vlogs**
Bene veut du **sound design en plus du motion design**. Ce n'est pas de la musique (il ajoute toujours son son tendance sur Insta) : ce sont des bruitages qui donnent du relief.
- **Chaque motion design a son son** : texte qui arrive = whoosh court ou « swipe » ; carte / bloc qui s'ouvre = clic ou « pop » sec ; texte écho = léger « tchk » répété ; sticker / contour = « snap » ; compte-tours (RPE) = montée de régime moteur ; effets manga = impact sec.
- **Transitions** : whoosh à chaque coupe de lieu, impact grave sur les néons (déjà validé).
- **Entraînement** : renforcer les vrais sons du rush sur les temps forts (barre qui retombe, disques, souffle, corde, pas de course) plutôt que d'inventer ; « hit » grave sur la répétition clé ; ralenti = son étiré plus grave.
- **Vlog** : ambiances discrètes (rue, réveil, porte, café…) sous les plans qui en manquent, toujours sous la voix ou le son du plan.
- **Dosage** : bruitages 8–12 dB sous la voix / le son principal, jamais par-dessus une parole, rien de « cartoon » ; le tout reste à -14 LUFS.
- Outils : `whoosh`, `impact` (`reel-weightlifting/build_weightlifting.py`) ; sons générés en code ou banques libres de droits uniquement.
