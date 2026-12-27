# OricPOP

Portage de *Prince of Persia* (Apple II, code source de Jordan Mechner) sur **Oric Atmos avec LOCI**, sous l'émulateur **Phosphoric**. Le code d'origine du jeu est réutilisé tel quel (traduit en 6502 NMOS) ; seule la couche matérielle (dessin hires, son AY-3-8910, clavier, chargement par la LOCI) est réécrite.

Version : `0.1.0` (sprint 1 terminé : audit NMOS, dessin par tables, convertisseur d'images).

> **Statut** : aucun code de jeu pour l'instant. L'étude de faisabilité (formats d'écran, mémoire, cycles, LOCI) est dans le projet frère `Neo6502POP`, fichier `docs/ETUDE-ORIC.md`, avec les essais et mesures reprises par ce projet. Le plan est dans `docs/PLAN.md`.

## Choix retenus par l'étude
- Plate-forme : Phosphoric seul (pas de LOCI matérielle).
- Zone de jeu : **format C, 240×200 pixels** (tout l'écran hires), images réduites par facteurs 0,857 en largeur et 1,042 en hauteur ; blocs de décor de 24 pixels = 4 octets.
- Dessin : décalage par tables (comme `HIRES.S` de l'Apple II), environ 14 200 cycles pour un prince.
- Mémoire : images chargées par salle depuis la LOCI.

## Tests
```bash
python3 -m pytest tests/ -q -p no:cacheprovider
```

⚠️ Avertissement : ce programme est un programme généré par Claude Code sous la supervision d'un être humain : il a été utilisé pour améliorer, développer, rendre compatible ou traduire ce logiciel.

## Lancer

- `make run_boot` (ou `make boot` puis `phosphoric --loci --loci-usb build/oric/cle --tape build/boot/POP.TAP --fast-load`) : le jeu démarre seul depuis `POP.TAP`, sans `run_oric.py`.
- Après la mort du prince, ESPACE relance le niveau (sans message à l'écran pour l'instant).
- `make run_fin` : le programme de fin indépendant (`FIN.TAP`), un ciel de nuit où la princesse et le prince s'étreignent.
- `make run_oric` (ou `make run_oric LEVEL=4`) : ouvre Phosphoric sur le niveau, dessiné par le code d'origine du jeu sur un Oric Atmos émulé, et lance la boucle d'images : flèches gauche/droite/haut/bas et ESPACE (bouton) font agir le prince. Cadence de 12 images par seconde pour la logique du jeu (quand le dessin avec un garde dépasse le budget, un dessin sur deux est sauté : l'affichage tombe alors à 6 images par seconde environ). Le prince clignote quand il bouge (un seul écran hires, pas de double tampon).
- `make test` : tous les tests.
