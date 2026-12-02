# Reel #12 « WEIGHT LIFTING SESSION » — la suite de la séance à deux (30 nov. 2026)

**v2 : 78,4 s** (v1 : 69,8 s), sans sous-titres, couleurs d'origine (BT.709), aucun zoom / ralenti / flash / flou.
Source : `VID_20261130_064630_420_bsl.mp4` (4 min 05, envoyée par Bene dans le chat, déjà mise bout à bout par lui).

Déroulé (ordre de la séance) : **titre « WEIGHT LIFTING SESSION » derrière Bene** (mur vide → il passe devant la caméra et
marche jusqu'à la barre, les lettres restent derrière lui) → son arraché → arraché de Thomas → arraché de Thomas, il tombe en arrière
et éclate de rire → arraché lourd de Bene → *néon* → épaulé-jeté de Bene → jeté de Thomas + sa joie → *néon* → squats à deux →
fin parlée (Thomas au sol « cette séance était comment ? », selfie de Bene « à la prochaine »).

- Répétitions entières, coupes entre les reps, calées sur le point le plus calme du son (±60 ms).
- 3 transitions néon orange + whoosh / impact, **sans le flou de mouvement** de la v. « vlog » (consigne « pas de flou »).
- Titre : `effets.fx_derriere`, Anton blanc, 3 lignes, détourage u2net_human_seg (≈ 4,4 s).
- Son : une seule chaîne (réglage voix du 21 nov.), -14 LUFS mesuré sur la fin parlée, pas de musique.
- Export 1080×1920, 30 i/s, CRF 12 preset slow, AAC 320k (≈ 200 Mo).

`python build_weightlifting.py plan` → `stills T…` → (sans argument) vidéo ; `python thumb_weightlifting.py` (miniature : jeté, titre en bas).
Variables : `SRC` (rush), `WORK` (sortie). Rendu ≈ 10 min sur 2 cœurs.

## v2 (30 nov., retours de Bene)
- **Le pote = Thomas** (celui qui tombe) ; Bene = l'autre.
- « **SNATCH** » puis « **CLEAN & JERK** » en **texte écho derrière Bene** (`effets.fx_texte_echo`, mot plein + 2 copies en contour,
  Anton blanc) sur le mur, **avant que la barre monte** (le détourage ne couvre que la personne, pas la barre).
  Le plan d'épaulé-jeté démarre 2 s plus tôt (Bene qui se place) pour laisser le temps au mot.
- + un **arraché réussi de Thomas** (squat snatch, debout barre au-dessus de la tête), sinon « on dirait qu'il loupe tous ses lifts ».
- Durée : Bene accepte de dépasser un peu 1 min 10 pour ça.

## Version finale (30 nov., montage de Bene) — `build_final.py`
Bene a refait le montage lui-même à partir de la v2 (73,9 s, ses textes gardés) et demande seulement de « l'embellir » :
**ne toucher à aucune coupe** + des **transitions entre chaque plan**. Les transitions sont posées par-dessus ses 9 coupes :
néon orange + whoosh + impact sur les 3 grands changements (Bene → Thomas, → épaulé-jeté, → squats), **glissé** rapide
(l'image pousse la suivante, 0,4 s, sens alterné, sans flou ni flash) + whoosh sur les 6 autres. Son d'origine de Bene + bruitages.
⚠️ Lire les images dans le flux (tampon de 8 images) : un `-ss` image par image tombe parfois une image trop tard.
➡️ Quand Bene demande « des transitions entre chaque », il accepte plus de 3 transitions : néons sur les gros changements, glissés ailleurs.

## Story 15 s (2 déc.) — `build_story.py`
« Un truc qui claque, qui donne envie » : titre derrière Bene → arraché lourd de Bene → arraché de Thomas → jeté de Bene
(séance Apocalypse, `VID_20261126_151817`) → jeté de Bene → jeté de Thomas + sa joie → selfie sourire. Vitesse réelle,
un temps fort par plan, 3 néons + 3 glissés + whooshs, chaque plan ramené au même volume. Pas de musique (Bene ajoute le son).
