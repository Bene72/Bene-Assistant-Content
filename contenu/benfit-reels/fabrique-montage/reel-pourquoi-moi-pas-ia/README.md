# Reel #22 « Pourquoi moi et pas l'IA ? » (15 déc. 2026)

Enregistrement d'écran (Bene lit la réponse de ChatGPT, sa tête en bulle en haut à droite), 720x1600, 260 s → **99,3 s**.
Demande : « condense en 90–100 s, **juste le découpage, zéro effet, pas de sous-titres** » ; garder l'aspect **fou / rigolo** plutôt que
le contenu, **tous les moments où il approche sa tête de l'écran** (détectés par la taille du visage YuNet : 24,8 s, 92,8 s, la fin),
les moments où il crie, le « promis j'arrête le café avant 17 h » et la fin.

`python decoupe.py video_1797354464889.mp4 sortie.mp4` : coupe chaque passage à part (-ss avant -i, 30 i/s, CRF 12)
puis assemble sans réencoder (un seul filtre avec 10 coupes = mémoire saturée).

Pièges : Parakeet bascule en anglais sur ce rush → Whisper par fenêtres de 6 s ; Whisper invente parfois des mots aux raccords
(« est-ce que t'es bon ») → comparer l'énergie du son source / monté. Son d'origine laissé tel quel (-19,9 LUFS).
