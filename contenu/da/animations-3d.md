# DA — Animations 3D d'athlète

Fabrique et exemple de référence : [`contenu/benfit-3d/`](../benfit-3d/) (`exemples/arrache/reference_v2.mp4`).
**La v2 de l'arraché est la qualité minimale** pour toutes les prochaines animations (validée nov. 2026 : « c'est totalement ça »).

## Le style
- **Athlète** : corps humain réaliste noir mat ; débardeur + short **bleu marine BEN&FIT** avec ceinture blanche ; chaussures blanches.
- **Barre** : disques bleu marine / blancs, **posée au sol au départ**, mains fermées sur la barre, pieds à plat.
- **Décor** : plateforme d'haltéro bois/caoutchouc avec **liseré bleu lumineux**, studio sombre, caméra fixe de trois quarts.
- **Format** : 9:16, ~12 s, à mettre en boucle = mouvement à vitesse réelle **sans texte** (pour couper au montage), puis **ralenti annoté** : titre « ARRACHÉ / au ralenti », phases numérotées en bloc bleu marine + consigne technique, police Coda.

## v3 en test (11 déc. 2026)
Bene trouvait le mannequin et la fluidité d'un Reel concurrent meilleurs (athlète « statue » clair, IA vidéo probable).
Test v3 : corps musclé clair torse nu, short bleu vif, spot au-dessus, fond noir, sol réfléchissant, flou de mouvement,
buste articulé. Tests livrés : box jump, wall ball, arraché. **Validé par Bene le 11 déc. (« J'aime beaucoup ») : la v3 devient le style de référence** (`scripts/rig3.py`), la v2 est archivée.
Pour égaler le réalisme d'une IA vidéo : notre rendu peut servir de guide de mouvement dans un outil payant (Runway, Kling…), côté Bene.

## Prochains mouvements envisagés
Épaulé-jeté.

## Bibliothèque haltéro v3 (12 déc. 2026)
Tall snatch, snatch balance, muscle snatch, hang power snatch, muscle clean, hang power clean, push jerk, split jerk, épaulé-jeté : clips dans `contenu/benfit-3d/exemples/haltero/` (construits image par image, sans vidéo source).

- Épaulés (12 déc., retour de Bene) : **coudes vers l'avant**, jamais de tirage menton. Après l'extension, la barre passe au ventre (ancrage `chp`) puis les coudes tournent vers l'avant sous la barre jusqu'au rack.
- Position haute de l'épaulé / départ du jeté (12 déc., 2e retour de Bene) : **coudes devant**, jamais sur les côtés. Main cassée en arrière, doigts sous la barre, poignet au-dessus de l'épaule.
