# Reel #15 « Perte de gras / métabolisme » — face caméra canapé (7 déc. 2026)

Rush : `VID_20261207_145409.mp4` (téléphone, 178 s, 60 i/s). 2ᵉ angle `P1011456` (caméra, .rar en 5 parties) : partie 1 manquante → **v1 au téléphone seul**, synchro des 2 angles à faire quand Bene l'envoie.

- `python build_metabolisme.py long` → bloc complet (2 min 18 après coupes) ; `court` → 78,6 s.
- `python build_metabolisme.py court son` → refait seulement le son (-14 LUFS mesuré en stéréo).
- Coupes : pauses (silencedetect -38 dB) + « euh » entre deux mots (`TROUS`), répétitions retirées.
- Punch-ins alternés 1,00 / 1,12 / 1,06 / 1,18 centrés sur le visage ; poussée douce 0,3 s à chaque nouvelle notion.
- Cartes mots-clés : bloc marine + Anton blanc + trait bleu vif, sous-titre Coda marine (MUSCLE, MACROS, NEAT, 10 000 PAS, CARDIO, FATIGUE, SOMMEIL, STRESS, BILAN HORMONAL, PLAISIR).
- Rendu morceau par morceau (`-ss` avant `-i`) : un seul graphe ffmpeg avec 40 `trim` dépasse 8 Go de mémoire.
- Pas de sous-titres en v1 : passages douteux à valider (« flicky control », « la bonne tambour(ille) et la bonne sauce »).
