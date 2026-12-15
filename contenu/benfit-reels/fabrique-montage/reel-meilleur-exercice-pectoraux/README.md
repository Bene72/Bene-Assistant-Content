# Reel #21 « Le meilleur exercice pour les pectoraux » (15 déc. 2026)

Face caméra canapé, 2 angles, **82,9 s** choisis dans 4 min 18 de rush. Cible : athlètes confirmés.

## Rushs (envoyés dans la conversation, pas dans la Release)
- Caméra de face (son, 1440x2560) : `VID_20261214_131008_390_bsl_1.mp4` — micro OK.
- Téléphone de profil (1440x2560) : `VID_20261214_131505_352_bsl.mp4` — **téléphone = caméra + 7,22 s** (corrélation du son, stable).

## Demande du jour (à retenir)
« Fais-moi juste les cuts, le sound design et **2 animations max tout compris**, je gère le reste » :
pas d'étalonnage, pas de transition, pas de carte de fin, pas de miniature ni de caption.
- Sous-titres en **police Coda (ExtraBold, comme CapCut)** et palette **« mélange 2 » : bleu nuit #141B3C, lilas #C9B8F5, orange #FF7A2F** (blanc contour bleu nuit ; mots-clés en bloc lilas, mots chocs en bloc orange). Même palette sur les 2 animations.
- Animation 1 : « BRAS + AVANT-BRAS · 55 CM ≠ 70 CM » en blocs bleu nuit (Anton), « ≠ » orange dessiné au trait (Anton n'a pas ce glyphe).
- Animation 2 : la liste qui s'allume **derrière lui** : STIMULATION / PROGRESSION / EXÉCUTION (lilas pâle → bleu nuit quand il dit le mot).
- Sound design : impact sur « décliné », souffles sur les recadrages, ticks / clics sur les animations.
- Validé du premier coup (« ça me va parfaitement »).

## Étapes
```
export EFFETS=…/fabrique-montage/effets
python plan.py ; python regard.py ; python align.py   # plan, regard.json, mots.json
python wcheck.py                                      # Whisper : vérifie le 1er / dernier mot de chaque plan
python build_pecs.py stills 4 27.5 46.5               # images de contrôle
python build_pecs.py son                              # voix « moins isolée » -14 LUFS + bruitages
DRAFT=1 python build_pecs.py final                    # brouillon 720p (≈ 6 min)
python build_pecs.py final                            # rendu final UNE passe (≈ 6 min, 284 Mo)
```

## Pièges du jour
- Le rendu se fait en **une seule passe** (décodage des 2 angles → habillage → encodeur), sans fichier intermédiaire.
- Centre du visage par YuNet (pas de détourage) pour le recadrage ; le détourage (`segmentation.py`) ne sert qu'à l'animation derrière lui.
- Après recalage des changements d'angle, les passages de moins de 0,8 s sont supprimés (sinon ça clignote).
- Un « C'est » restait au début de « Le meilleur exercice dépend… » → début décalé à 125,05 s. Toujours retranscrire l'audio monté.
- Mots incertains : « sur cet ex… » et « Fais-le en fait » coupés (transcriptions en désaccord) ; « c'est pas le même rapport » (ou « et pas ») ; « tout le monde dit que je l'aime pas, et moi j'adore » (ou « je n'aime pas, mais moi »).
