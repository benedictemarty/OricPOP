# OricPOP

Portage de *Prince of Persia* (Apple II, code source de Jordan Mechner) sur **Oric Atmos avec LOCI**, sous l'émulateur **Phosphoric**. Le code d'origine du jeu est réutilisé (traduit en 6502 NMOS et réadressé) ; la couche matérielle (dessin hires, son AY-3-8912, clavier, chargement par la LOCI) est réécrite.

Version : `0.8.1` (écran titre et menu, puis le jeu : déplacements, salles, combats, sons, règles de la partie, changement de niveau, mort et reprise, scènes de la princesse, airs, épilogue).

![Niveau 1 sur l'Oric](docs/run-oric-niveau1.png)

⚠️ Avertissement : ce programme est un programme généré par Claude Code sous la supervision d'un être humain : il a été utilisé pour améliorer, développer, rendre compatible ou traduire ce logiciel.

## In English

Amateur port of *Prince of Persia* (Apple II, from the source code published by Jordan Mechner) to the **Oric-1 48K and Atmos with a LOCI cartridge**. Beta: all 14 levels are in, but nobody has played it from start to end, and it has **only been tested in the Phosphoric emulator, never on a real Oric**. Testers with a real Oric and a LOCI are very welcome: please open an issue.

- Play in the browser: <https://prophet.3617.fr/oric/phosphoric.html?media=%2Ffiles%2Fprinceofpersia-oric%2F0%2FPOP.TAP&loci=1>
- Files for a real machine: <https://prophet.3617.fr/files/princeofpersia-oric/1/princeofpersia-oric.zip>. Unzip at the root of a USB drive, plug it into the LOCI, mount `POP.TAP` as a tape, then type `CLOAD""`.

The code written for this port is licensed under the **EUPL-1.2** (see `LICENSE`). This does not cover what comes from the original game: `src/input_orig.s`, `src/temps_orig.s`, the screenshots, and the assembled game files.

Not affiliated with Ubisoft, owner of the *Prince of Persia* trademark. The rest of the documentation is in French.

## État

| Fonction | État |
|---|---|
| Décors des 14 niveaux, changement de salle et de niveau | fait |
| Prince, gardes, combat, herses, planches, torches | fait |
| Effets sonores | faits (vérifiés sur les registres du PSG, pas à l'oreille) |
| Mort du prince : ESPACE relance le niveau | fait, avec message |
| Clé USB illisible : message et nouvel essai | fait |
| Carte LOCI absente (Oricutron, par exemple, ne l'émule pas) : message « CARTE LOCI ABSENTE : ELLE EST REQUISE », puis arrêt | fait |
| Écran titre, menu (niveau, musique, commandes, à propos) et musique du titre | fait |
| Points de vie, messages, limite de 60 minutes, sorties de tous les niveaux | fait |
| Scènes de la princesse : avant les niveaux 2, 4, 6, 8, 9 et 12, à la victoire et quand le temps est écoulé | faites, avec musique ; ESPACE les passe |
| Début de l'histoire, en commençant au niveau 1 : premier texte, scène du vizir (tonnerre et éclairs), second texte | fait ; ESPACE mène tout de suite au jeu |
| Texte de la victoire, entre les retrouvailles et l'épilogue | fait |
| Bruitages d'origine (`SOUND.S`), claquement par claquement | faits |
| Airs du jeu (danger, potion, victoire, escalier, mort...) | faits : airs originaux, la musique d'origine n'est pas publiée |
| Victoire (niveau 14) : épilogue, puis retour à l'écran titre | fait |
| Oric-1 (ROM BASIC 1.0) | essayé à la main sous Phosphoric : titre, menu, scène du vizir, niveaux 1 et 4 ; les essais automatiques n'utilisent que l'Atmos |
| Essai sur un Oric réel avec LOCI | jamais fait : tout est vérifié sous Phosphoric seulement |

Aucune partie n'a été jouée du début à la fin : les essais automatiques couvrent des situations choisies. Le détail est dans `docs/agile/BACKLOG.md`.

## Prérequis

- Le projet `Neo6502POP`, construit (`build/asm`), avec son sous-module du code d'origine : `~/Projets/Neo6502POP`, ou la variable `POP_NEO`.
- Phosphoric (essayé avec la version 2.31.26), son outil `bin2tap` et la ROM de l'Atmos : `~/Projets/Phosphoric`, ou les variables `ORIC_EMU`, `BIN2TAP` et `ORIC_ROM`.
- `64tass` (1.60), Python 3 (essayé avec 3.13), puis `pip install -r requirements.txt` (`pytest`, `Pillow`).
- Sans ces outils, `make test` saute les essais concernés et dit ce qui manque.

## Lancer

| Commande | Effet |
|---|---|
| `make run` (ou `make run_boot`) | fabrique `POP.TAP` et la clé, puis ouvre Phosphoric : écran titre, menu, puis le jeu |
| `make boot LEVEL=4 ROOM=3` | fabrique seulement, avec un autre départ (niveau, salle) |
| `make run_oric LEVEL=4` | charge le jeu directement en mémoire, sans passer par la cassette |
| `make run_fin` | l'épilogue seul (`FIN.TAP`) : ciel de nuit, le prince et la princesse s'étreignent |
| `make carte` | réécrit la carte mémoire `docs/CARTE.md` |
| `make jaquettes` | refait les deux jaquettes à imprimer (boîtier DVD, 273 x 183 mm) : `docs/jaquettes/oric.pdf` (Oric-1 et Atmos avec LOCI) et `neo6502.pdf` |
| `make test` | tous les essais |

Fichiers produits : `build/boot/POP.TAP` et la clé `build/oric/cle`. À la main : `phosphoric --loci --loci-usb build/oric/cle --tape build/boot/POP.TAP --fast-load`.

**Menu** : flèches haut et bas pour choisir, gauche et droite pour le niveau, ESPACE ou RETURN pour valider.

**Commandes** : flèches pour se déplacer, sauter et se baisser ; ESPACE est le bouton (agir, attaquer).

**Cadence** : 12 images par seconde pour la logique du jeu. Quand une image prend trop de temps, son dessin est sauté : environ 11 images affichées par seconde avec un garde, 10 en combat (mesuré sous Phosphoric sur trois scènes). Chaque image est composée hors de l'écran ; l'Oric n'a qu'un écran hires, une coupure entre deux images peut donc se voir.

## Organisation

- `src/main.s` : le programme ; les autres `src/*.s` : bibliothèques de l'Oric ; `src/compo.s` : composition de l'écran ; `src/boot.s` : chargeur ; `src/titre.s` : écran titre et menu ; `src/fin.s` : programme de fin.
- `prophet/` : paquets Neo6502 et Oric pour le dépôt prophet.3617.fr (`construire.py` les fabrique dans `build/prophet`, `publier.sh` les met en ligne ; `lecteur-usb.js` ajoute au lecteur web la clé USB de la LOCI, tirée de l'archive du paquet, pour le bouton « Jouer »).
- `tools/relocate_oric.py` : réadresse le code d'origine ; `tools/construire.py` : assemble le jeu et prépare la clé.
- `docs/CARTE.md` : carte mémoire actuelle (générée) ; `docs/MOTEUR.md` : journal technique, étape par étape ; `docs/PLAN.md` : plan ; `docs/agile/` : vision, backlog, sprints.
- `docs/AUDIT-NMOS.md`, `DESSIN.md`, `IMAGES.md`, `SALLE.md`, `LOCI.md` : une page par sujet. L'étude de faisabilité est dans `Neo6502POP`, `docs/ETUDE-ORIC.md`.

## Droits

Le code source de l'Apple II a été publié par Jordan Mechner, dont le README précise que cette publication n'accorde aucun droit sur *Prince of Persia*, marque et jeu d'Ubisoft. Projet d'amateur, sans lien avec Ubisoft. Ce dépôt est public depuis le 29 décembre 2026.

Le code écrit pour ce portage est sous licence **EUPL-1.2** (fichier `LICENSE`). Elle ne couvre pas ce qui vient du jeu d'origine, sur quoi ce projet ne peut accorder aucun droit :

- `src/input_orig.s` et `src/temps_orig.s`, courtes routines tirées du code source de l'Apple II ;
- les captures du jeu et les images qui en sont tirées (`docs/`) ;
- le jeu assemblé (`POP.TAP` et le dossier `POP`), qui contient le code et les images d'origine.
