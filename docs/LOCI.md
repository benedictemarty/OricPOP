# Chargement des images d'une salle par la LOCI (US-005, étape E5)

`src/chargesalle.s` (essais ; `jsr charger_salle`, A = niveau, X = salle) lit `POP/NNSS.BIN` (images de la salle) et
`POP/NNSS.LST` (liste de dessin de SURE) depuis la clé USB, dans les tampons `BUF_IMG` ($2000, 5 Ko) et
`BUF_LST` ($3400, 1 Ko), puis règle `D_IMG` et `D_LST` pour `salle` (E4). Carry = 1 et errno de la LOCI en
cas d'erreur. Les fichiers ne sont ouverts qu'en lecture ; les noms sont sous `POP\` pour ne pas toucher au
reste de la clé.

Protocole (validé par l'étude sur le vrai firmware co-simulé) : nom empilé à l'envers sur la pile XRAM,
`OPEN`, `READ_XRAM` vers la XRAM, `CLOSE`, puis copie XRAM → RAM par `RW0`. L'octet de poids fort de la
longueur lue sert de drapeau d'erreur ($FF).

## Tests (`tests/test_loci.py`, Phosphoric avec une clé simulée par un dossier)
- quatre salles (niveaux 1, 4, 12) : chargées par la LOCI, fichier arrivé intact en RAM, rendu **identique
  à la référence Python** ;
- coût du chargement : **41 000 cycles** (niveau 1 salle 1, 2 249 + 361 octets) à **49 000** (niveau 4
  salle 5) ;
- fichier absent : le programme s'arrête en `erreur`, errno non nul, rien n'est dessiné ;
- la clé n'est pas modifiée et ne contient que `POP\`.

## Limites
Ces cycles sont ceux du modèle interne de Phosphoric, qui rend la lecture instantanée : seule la copie est
comptée. La vitesse réelle d'une LOCI n'est pas mesurable ici (pas de matériel). Même au coût de la copie,
une salle se charge en 4 centièmes de seconde à 1 MHz. Un seul octet de longueur est testé pour l'erreur
(OPEN) ; une erreur de lecture libère le descripteur mais n'a pas de test dédié.

Dans le jeu, les salles et les niveaux sont lus par `charger_sur`, qui affiche un message et recommence en cas d'erreur (`docs/MOTEUR.md`, E13-2).
