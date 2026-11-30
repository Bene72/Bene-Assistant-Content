# Reel #12 « WEIGHT LIFTING SESSION » — la suite de la séance à deux (30 nov. 2026)

69,8 s, sans sous-titres, couleurs d'origine (BT.709), aucun zoom / ralenti / flash / flou.
Source : `VID_20261130_064630_420_bsl.mp4` (4 min 05, envoyée par Bene dans le chat, déjà mise bout à bout par lui).

Déroulé (ordre de la séance) : **titre « WEIGHT LIFTING SESSION » derrière Bene** (mur vide → il passe devant la caméra et
marche jusqu'à la barre, les lettres restent derrière lui) → son arraché → arraché du pote → arraché du pote, il tombe en arrière
et éclate de rire → arraché lourd de Bene → *néon* → épaulé-jeté de Bene → jeté du pote + sa joie → *néon* → squats à deux →
fin parlée (le pote au sol « cette séance était comment ? », selfie de Bene « à la prochaine »).

- Répétitions entières, coupes entre les reps, calées sur le point le plus calme du son (±60 ms).
- 3 transitions néon orange + whoosh / impact, **sans le flou de mouvement** de la v. « vlog » (consigne « pas de flou »).
- Titre : `effets.fx_derriere`, Anton blanc, 3 lignes, détourage u2net_human_seg (≈ 4,4 s).
- Son : une seule chaîne (réglage voix du 21 nov.), -14 LUFS mesuré sur la fin parlée, pas de musique.
- Export 1080×1920, 30 i/s, CRF 12 preset slow, AAC 320k (≈ 200 Mo).

`python build_weightlifting.py plan` → `stills T…` → (sans argument) vidéo ; `python thumb_weightlifting.py` (miniature : jeté, titre en bas).
Variables : `SRC` (rush), `WORK` (sortie). Rendu ≈ 10 min sur 2 cœurs.
