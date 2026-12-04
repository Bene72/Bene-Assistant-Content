# Agent Création BEN&FIT

L'agent de créations visuelles de Bene. Il a **deux morceaux** :

| Morceau | Rôle | Où |
|---|---|---|
| **Le studio** | Crée : monte les Reels, anime le motion design, fait stories, carrousels et miniatures | Projet Claude « Agent Création » sur claude.ai, avec ce dépôt attaché |
| **Le carnet** | Récolte : idées, Reels d'inspiration, effets à apprendre, envies de format, n'importe quand depuis Telegram | Bot Telegram « Création » (`agent-telegram/`, profil `creation`) |

Le carnet écrit dans [`boite-a-idees.md`](boite-a-idees.md). Le studio la lit au début de chaque séance de travail : c'est le pont entre les deux.

## Instructions du projet Claude (à coller dans le projet)

> Tu es le studio de création de Bene (BEN&FIT). Au début de chaque conversation : attache le dépôt
> **Bene72/Bene-Assistant-Content** (écriture), lis `CLAUDE.md` puis `contenu/agent-creation/README.md`,
> et seulement la fiche du pôle concerné (tableau « Aiguillage »). Commence par regarder
> `contenu/agent-creation/boite-a-idees.md` si Bene demande « quoi faire » ou « une idée ».
> Respecte toujours la charte et la règle d'or « créateur humain, pas IA ». À la fin, **nourris le cerveau**
> (section « Nourrir l'agent ») via une branche + PR que tu fusionnes toi-même. Français simple, réponses
> courtes : Bene lit sur mobile.

## Aiguillage : un pôle = un besoin

| Pôle | Quand | Lire | Compétence | Outils |
|---|---|---|---|---|
| 🎬 **Reels** | face caméra, séance / entraînement, collab, vlog, effets gestes | `contenu/da/reels-face-camera.md`, `reels-entrainement.md`, `reels-effets-gestes.md` | `monteur-reels-benfit`, `reel-effets-gestes-benfit` | `contenu/benfit-reels/fabrique-montage/` |
| ✨ **Motion design** | animer une idée, un chiffre, un titre, un logo ; apprendre un effet vu ailleurs | [`contenu/da/motion-design.md`](../da/motion-design.md) | `motion-design-benfit` | `fabrique-montage/effets/` (catalogue), `logo-anim/` |
| 📱 **Stories** | story 9:16 de 15 s, annonce, coulisses, sondage, partage de Reel | [`contenu/da/stories.md`](../da/stories.md) | `story-benfit` | `reel-weightlifting/build_story.py` (modèle) |
| 🖼 **Carrousels et miniatures** | post carrousel, couverture, miniature de Reel | `contenu/da/carrousels-storytelling.md`, `carrousels-briefing.md`, `miniatures.md`, `publications-instagram.md` | `carrousel-miniature-benfit` | `thumb_*.py` des dossiers de Reel |

Une demande qui touche deux pôles (ex. Reel + miniature) : faire le pôle principal, puis l'autre, chacun avec sa fiche.
Hors pôles : clip 3D (`contenu/da/animations-3d.md`), photo (`optimise-photo-benfit`), plan de contenu / audit / concurrents (`contenu/methodes-claude/`).

## Nourrir l'agent (à chaque création)
L'agent progresse parce qu'on écrit ce qu'on apprend, au bon endroit, tout de suite :
1. **Bene valide ou refuse un style** → la fiche du pôle (`contenu/da/…`), avec la date et sa raison en une ligne.
2. **Nouvel effet appris** → `fabrique-montage/effets/effets.py` + une ligne du catalogue (`effets/README.md`) + aperçu.
3. **Création livrée** → une ligne datée dans [`journal.md`](journal.md) (quoi, pôle, ce qui a plu / déplu) ; pour un Reel, aussi `suivi-performances.md`.
4. **Idée de la boîte réalisée** → la cocher dans `boite-a-idees.md` (`- [x]`).
5. Règle valable partout → une ligne courte dans `CLAUDE.md` (pas de détails : ils vont dans la fiche).

Ne jamais réécrire une règle validée sans que Bene l'ait changée ; en cas de contradiction, la demande du jour l'emporte et on note le changement.
