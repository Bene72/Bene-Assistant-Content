# Reel #18 « TRAINING » — séance arraché + épaules (10 déc. 2026)

Source : `VID_20261210_080316_936_bsl.mp4` (2 min 53, 60 i/s, 8 plans déjà mis bout à bout par Bene, envoyée dans le chat). Résultat : **73 s** (v3).

Demande : « sélectionner les moments forts, cut, motion design + sound design, très humain, 3–4 animations, entre 70 et 80 s ».

## Déroulé (ordre de la séance, répétitions entières, vitesse réelle)
arraché n°1 (titre derrière lui) → arraché + squat bras tendus → *néon* → le pote, tirages de face → de profil →
arrachés (2e angle) → arraché lourd (3e angle, **compte-tours RPE 9/10**) → **le raté + « oh sh*t »** (lignes manga + bulle) →
*néon* → développé haltères (**contour sticker**) → élévations latérales → machine → *néon* → curls du pote + leur échange.

- Coupe sèche entre deux reps du même plan, glissé + whoosh aux changements d'angle, néon + whoosh + impact aux 3 grands changements.
- Points de coupe calés sur le son le plus calme (±60 ms). Couleurs d'origine BT.709, aucun zoom / ralenti / flou.
- Sound design : whooshs du titre, montée de régime moteur sous le compte-tours, « hit » grave à la réception de l'arraché lourd,
  impact + clic sur le manga, « snap » sur le sticker. Sons d'origine ramenés au même niveau par plan, -14 LUFS, pas de musique.

`python build_seance_arrache.py plan` → `stills T…` → (sans argument) vidéo ; `python thumb_seance_arrache.py` (miniature : arraché lourd, 81,3 s).
Variables : `SRC`, `WORK`. Prérequis : pycairo, onnxruntime, `~/.u2net/u2net_human_seg.onnx`.

## À retenir
- Lire les plans avec `-ss` **avant** `-i` (recherche rapide, précise à l'image) : avec un `select` depuis le début du fichier,
  un rush HEVC de 3 min met plus de 10 min rien que pour quelques images de contrôle.
- Le titre derrière Bene ne doit pas croiser la barre (le détourage ne prend que la personne) : le poser pendant la mise en place.

- v3 (10 déc., 22 h 45) : titre « TRAINING » (Bene : « c'est pas vraiment Snatch, c'est entraînement »), dernier bloc d'arrachés raccourci (arraché lourd 78,2–82,4 s, raté à partir de 90,25 s), compte-tours 2,8 s.
