# Reel #20 « Vouloir développer toutes ses qualités en même temps » (14 déc. 2026)

Face caméra canapé, 2 angles, 84,7 s (82,8 s de parole + 1,9 s de carte de fin). Cible : athlètes confirmés (HYROX, CrossFit, hybrides).

## Rushs
- Caméra de face (son, 1440x2560, HEVC) : `VID_20261214_070625_091_bsl.mp4` — **micro OK, on garde son son**.
- Téléphone de profil (1080x1920) : `VID_20261214_071037_757_bsl.mp4` — même prise, **téléphone = caméra + 2,214 s** (corrélation du son, stable du début à la fin).
- Envoyés dans la conversation (pas dans la Release « rushs »).

## v2 (14 déc., retours de Bene)
- **L'angle suit son regard** : `regard.py` mesure sur les 2 caméras si son visage est de face (YuNet : décalage du nez / milieu des yeux). Caméra de face > −0,24 → face ; < −0,30 → profil (entre les deux : on garde). 1 s minimum par angle, changement recalé sur le point calme à ±0,35 s. Modèle : `face_detection_yunet_2023mar.onnx` via `media.githubusercontent.com` (le lien GitHub « raw » renvoie un pointeur LFS).
- Motion designs « moins IA » : les 4 qualités en Anton marine **derrière lui** qui s'allument puis s'éteignent (grésillement), graphe en **aplat marine net**, + 2 mots-clés derrière lui (« PRIORITÉS », « DU TEMPS »).
- Après le brouillon (validé, « j'adore ») : **compte-tours retiré**, et retouche très légère du **profil seulement** (« pas propre au niveau des lumières ») : courbe qui adoucit les hautes lumières, image un peu plus dense, teinte rapprochée de la face. La face n'est pas retouchée davantage.
- `DRAFT=1 python build_qualites.py final` → brouillon rapide (CRF 24) à valider, puis un seul rendu final qualité max.

## Étapes
```
python regard.py                     # regard.json : où il regarde, sur les 2 caméras
python plan.py                       # plan de coupe (temps caméra) recalé au point le plus calme (±30 ms)
python align.py                      # mots.json : Parakeet sur chaque morceau, aligné sur le TEXTE EXACT du plan
python build_qualites.py base        # base.mkv : angles, punch-ins, étalonnage naturel, ×1,05
python build_qualites.py stills 1.5 33 49 …   # images de contrôle habillées ($WORK/stills)
python build_qualites.py son         # voix « moins isolée » -14 LUFS + bruitages
python build_qualites.py final       # BENFIT_qualites_en_meme_temps.mp4 (≈ 45 min sur 2 cœurs)
python thumb_qualites.py             # miniature
```
`$WORK` = `/home/claude/work/q` par défaut ; `$CAM` / `$TEL` = chemins des rushs.

## Pièges du jour
- **Parakeet bascule en anglais** sur certains passages (« You can program intelligent… ») avec des morceaux de 12 s : transcrire en morceaux de 2,5–5 s, et recouper les passages douteux avec Whisper medium (`language="fr"`).
- **Horodatages Parakeet décalés** de 0,2 à 0,4 s (souvent trop tôt) : ne pas couper sur ses temps. Couper sur l'énergie du son, puis **retranscrire chaque morceau** (Whisper) pour vérifier le premier et le dernier mot.
- Mots douteux tranchés : « vendre de la **prog** » (coupé au montage), « sans **tout** autant » (ses mots, gardés), « tu **vas** faire quoi » (3 transcriptions longues sur 4, les 2 micros ; à confirmer par Bene), « tu **ne** vas jamais monter ».
- Un bout de syllabe (fin de « du coup ») restait au début de « si tu montes l'un » : la retranscription du montage final l'a entendu comme « Donc » → début recalé sur le silence suivant (105,70 s). **Toujours retranscrire l'audio monté en entier**, les raccords s'entendent mieux en contexte.
- Pas de grain ajouté à l'export : avec `noise=alls=4:allf=t`, le fichier faisait 1,5 Go (148 Mb/s) ; les rushs ont déjà leur grain de caméra. Sans : ≈ 410 Mo.
- OpenCV 5 n'a plus les cascades de visage : le centre de la tête vient du détourage (`segmentation.py`, haut du masque).
- Titre gravé sur un **mur blanc** : le gris clair de `fx_titre_mur` ne se lit pas → nouveau paramètre `couleur=fx.NAVY`.
- Compte-tours plus petit : paramètre `echelle` (sinon les chiffres se tassent) ; `v_force` pour faire monter **puis redescendre** l'aiguille.
- Pas de vrai sourire dans la prise : miniature sur une image regard caméra (245 s), à refaire avec une photo souriante si Bene en envoie une. La figurine de l'étagère est floutée sur la miniature.
