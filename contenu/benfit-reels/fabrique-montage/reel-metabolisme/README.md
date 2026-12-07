# Reel #15 « Perte de gras / métabolisme » — face caméra canapé (7 déc. 2026)

Rush : `VID_20261207_145409.mp4` (téléphone, 178 s, 60 i/s). 2ᵉ angle `P1011456` (caméra, .rar en 5 parties) : partie 1 manquante → **v1 au téléphone seul**, synchro des 2 angles à faire quand Bene l'envoie.

- `python build_metabolisme.py long` → bloc complet (2 min 18 après coupes) ; `court` → 78,6 s.
- `python build_metabolisme.py court son` → refait seulement le son (-14 LUFS mesuré en stéréo).
- Coupes : pauses (silencedetect -38 dB) + « euh » entre deux mots (`TROUS`), répétitions retirées.
- Punch-ins alternés 1,00 / 1,12 / 1,06 / 1,18 centrés sur le visage ; poussée douce 0,3 s à chaque nouvelle notion.
- Cartes mots-clés : bloc marine + Anton blanc + trait bleu vif, sous-titre Coda marine (MUSCLE, MACROS, NEAT, 10 000 PAS, CARDIO, FATIGUE, SOMMEIL, STRESS, BILAN HORMONAL, PLAISIR).
- Rendu morceau par morceau (`-ss` avant `-i`) : un seul graphe ffmpeg avec 40 `trim` dépasse 8 Go de mémoire.
- Pas de sous-titres en v1 : passages douteux à valider (« flicky control », « la bonne tambour(ille) et la bonne sauce »).

## v2 — 2 angles (7 déc. 2026, soir) : `build_multicam.py`
- Face = caméra `P1011456.MP4` (4K, filmée couchée → `transpose=1`, fenêtre 9:16 sans l'ordinateur) ; profil = téléphone.
- **Le micro de la caméra n'a rien enregistré (-75 dB)** → son du téléphone sur les 2 angles. Conseil donné : test de 5 s avant chaque prise.
- Archive .rar en 5 parties ouverte avec libarchive (déjà sur la machine) via `archive_read_open_filenames`.
- Synchro par le mouvement (pas par le son) : caméra = téléphone + 2,49 s.
- Angle choisi par détection de visage de face (OpenCV 4, Haar) sur la caméra : de face → FACE, sinon → PROFIL ; phrase coupée si le regard change ≥ 1 s.
- Demandes de Bene : **pas d'effet de transition**, zooms (poussée lente 1,00→1,06 un plan sur deux, punch-ins), **1 carte de motion design toutes les 20–30 s** (cartes en bas de l'image, y = 1180).
- Fichiers > 400–500 Mo : découpés sans réencodage (`-f segment`), recollables avec `ffmpeg -f concat -c copy`.

## v3 — version courte sous-titrée (7 déc. 2026) : `build_soustitres.py`
- Repart de `court/v.mov` (2 angles + cartes). Sous-titres mot à mot (Coda blanc bord bleu, mots-clés en bloc bleu), ligne de base y = 1245 : sous le menton en plan serré, au-dessus des cartes (y ≥ 1300).
- 3 animations sur la 1re moitié : « MUSCLE » texte écho marine derrière lui · liste + MUSCLE / + CALORIES / + RESSOURCES au rythme de sa phrase · « 1 À 2 SEMAINES » derrière lui (on remet la personne par-dessus avec le masque).
- À faire valider : « psycho de full control » (entendu « free / flick control »).
