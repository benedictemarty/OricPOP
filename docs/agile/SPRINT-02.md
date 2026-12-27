# Sprint 2 : du décor au jeu (E4 à E12, 19 au 21 décembre 2026)

Fiche écrite après coup, le 27 décembre 2026, d'après l'historique git : ce sprint n'avait pas été planifié par écrit.

| Étape | Livrable | Essais |
|---|---|---|
| E4, E5 (US-004, US-005) | rendu d'une salle, chargement par la LOCI | `test_salle.py`, `test_loci.py` |
| E6 (US-006) | code d'origine en NMOS, personnages, page zéro, début de niveau, boucle d'images | `test_sure.py`, `test_lay.py`, `test_zp.py`, `test_initials.py`, `test_start.py` |
| E7 (US-007) | clavier, changement de salle, herses, planches | `test_clavier.py`, `test_start.py` |
| E8, E9 | dessin par bandes, garde, optimisations, 12 images par seconde | `test_peel.py`, `test_start.py` |
| E10 | combat, changement de niveau, sons | `test_start.py` |
| E11, E12 | `POP.TAP`, `FIN.TAP` | `test_boot.py`, `test_fin.py` |

Bilan : 197 essais, jeu lancé seul. Écarts : les étapes E8 à E12 n'avaient pas d'US ; la documentation générale et la version n'avaient pas suivi ;
la mort du prince et les erreurs de lecture n'étaient pas traitées (sprint 3).
