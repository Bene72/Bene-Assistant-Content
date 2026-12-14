# Prompt prêt — Reel face caméra BEN&FIT (canapé, 2 caméras)

> Créé le 14 déc. 2026 après le Reel #20. Bene copie le bloc ci-dessous, remplit les `[…]` et joint ses vidéos.
> Référence technique : `fabrique-montage/reel-qualites-en-meme-temps/` (plan.py, align.py, regard.py, build_qualites.py).

```
Monte mon prochain Reel Instagram BEN&FIT (face caméra). Skill « monteur-reels-benfit », dépôt Bene72/Bene-Assistant-Content (droits d'écriture). Lis CLAUDE.md puis contenu/benfit-reels/prompt-reel-face-camera.md, et pars des scripts de fabrique-montage/reel-qualites-en-meme-temps/.

RUSHS : les vidéos sont jointes (caméra de face + téléphone de profil, même prise). Son = caméra de face (micro branché), voix « moins isolée », -14 LUFS, pas de musique.

SUJET : [sujet]. Cible : athlètes confirmés (HYROX, CrossFit, hybrides). Durée : [80] s idéalement, 90 s max.

Applique la recette « face caméra » du fichier, sans me reposer de questions déjà réglées. Envoie d'abord le brouillon 720p, puis le rendu final qualité max quand je valide.
```

## La recette (ce que Claude applique sans redemander)

### 1. Sélection
- Transcrire en **morceaux courts** (2,5–5 s) avec Parakeet : en morceaux de 12 s, il bascule parfois en anglais. Recouper les passages douteux avec Whisper medium (`language="fr"`).
- Garder : l'accroche la plus forte dans les 3 premières secondes, les phrases chocs, les exemples concrets, une conclusion claire.
- Couper : les hésitations, les répétitions, les **reformulations** (« je refais », phrase recommencée), les blancs, les moments où il n'est pas devant la caméra. La coupe doit être **invisible** pour l'auditeur.
- **Ses mots exacts** dans les sous-titres. Si un mot est douteux, le dire à Bene.
- Couper sur l'**énergie du son** (les horodatages de Parakeet sont décalés de 0,2 à 0,4 s), puis **retranscrire chaque morceau et l'audio monté en entier** pour attraper une syllabe restée au raccord.

### 2. Montage
- **L'angle suit son regard** (`regard.py`) : il regarde la caméra de face → plan de face ; il regarde le téléphone → plan de profil. 1 s minimum par angle, changement entre deux mots.
- Punch-ins serré / large en alternance, accélération ×1,05.
- 2 à 3 transitions marquées sur les changements d'idée (néon orange, glissé, passage devant l'objectif), chacune avec son bruitage.

### 3. Image
- **Face** : étalonnage naturel léger (réglage de #20), on n'y touche pas plus.
- **Profil (téléphone)** : retouche très légère, seulement les hautes lumières (t-shirt et mur blanc moins brûlés), teinte rapprochée de la face.
- Pas de grain ajouté (les rushs ont déjà le leur).

### 4. Incrustation : UN seul système, la « liste qui s'allume »
C'est le seul effet d'incrustation que Bene garde (adoré sur #20, « FORCE / VITESSE / ENDURANCE / EXPLOSIVITÉ ») :
- Une **liste de 3 à 5 mots-clés en Anton, empilés en grand derrière lui** sur le mur.
- Chaque mot **apparaît en bleu marine au moment où il le dit**.
- Quand il dit l'idée inverse, les mots **s'éteignent un par un et passent en blanc pâle**, avec un petit grésillement et un clic.
- **1 à 2 fois par Reel**, sur les vrais moments forts. Code : `md_qualites` / `qual_etat` dans `build_qualites.py`.

**À ne plus faire** (« ça fait fond vert », « trop ») :
- mot géant isolé derrière lui (« PRIORITÉS », « DU TEMPS ») ;
- titre gravé sur le mur ;
- cartes en verre dépoli et interrupteurs façon iPhone ;
- compte-tours (sauf si Bene le demande).

Le reste reste léger : au plus 1 aplat marine net (graphe ou chiffre) et 2 ou 3 écritures Anton en blocs marine, un seul élément à l'écran à la fois.

### 5. Sous-titres et son
- Coda blanc, bords bleus, mots-clés dans un bloc `#2E6BFF`, ligne ≤ 920 px, jamais sur le visage.
- Chaque effet a son bruitage, discret sous la voix.

### 6. Rendu et livraison
1. **Brouillon** 720p (`preset veryfast`, CRF ~23) avec tout le montage, envoyé vite.
2. Après validation : **un seul rendu final** 1080×1920, 30 i/s, H.264 CRF 12, AAC 320k.
3. Vérifier : planches d'images, retranscription complète, LUFS. Dire qu'on ne peut pas écouter.
4. Livrer : vidéo, miniature (photo où il **sourit** : lui en demander une s'il n'y en a pas dans les rushs), caption et 5 hashtags.
5. **Caption** écrite comme il parle : accroche, 2 ou 3 petits paragraphes, question de fin. **Pas de liste numérotée « 01 / 02 / 03 »** ni de flèches (« ça fait GPT »).
6. Fiche dans `suivi-performances.md`, script dans `fabrique-montage/reel-<sujet>/`, ligne dans CLAUDE.md. Branche, PR et fusion faites par Claude.
