# Audit NMOS du code d'origine (US-001)

Question : le code d'origine de Prince of Persia, tel qu'il est traduit pour le Neo6502 (W65C02),
tourne-t-il sur le 6502 NMOS de l'Oric, qui n'a ni les instructions ni les modes d'adressage du 65C02 ?

## Méthode
`tools/audit_nmos.py` lit les 17 listings 64tass de `Neo6502POP/build/asm` et classe chaque
instruction d'après son **octet d'opcode** (12 270 instructions, données exclues). Contre-vérification :
chaque `.asm` est réassemblé avec `.cpu "6502"`, mode où 64tass refuse tout opcode 65C02.

## Résultat
**4 instructions sur 12 270 (0,03 %)** sont propres au 65C02, toutes dans `GRAFIX` :

| Adresse | Instruction | Rôle |
|---|---|---|
| `$0D8F` | `tsb $C036` | vitesse rapide de l'Apple IIgs (`FASTSPEED`) |
| `$0DA7` | `trb $C036` | retour à la vitesse normale (`NORMSPEED`) |
| `$0DB5`, `$0DC8` | `phy` | même routine : passage en mode 65816 pour le bord noir |

Ces quatre instructions appartiennent à du code **propre à l'Apple IIgs** (registre `$C036`, `xce`, `rep`,
`jsl`), gardé par le drapeau `IIGS` qui vaut 0 sur les autres machines. Sur l'Oric ces routines sont à
supprimer, pas à réécrire. Le réassemblage en 6502 ne signale que ces lignes (3 erreurs dans `GRAFIX`,
les deux `phy` comptant pour une définition en double).

Aucun autre module n'utilise `bra`, `stz`, `phx/phy/plx/ply`, `inc a`, `dec a`, `bit #imm`, `jmp (abs,x)`
ni l'adressage `(zp)` sans index.

## Autres pièges NMOS vérifiés
- `jmp (abs)` : aucune occurrence, donc pas de bogue de fin de page.
- Mode décimal : un seul `sed` (`SPECIALK`, décompte des minutes), qui lit ses drapeaux après `cld`
  et `tay`, donc hors du défaut NMOS sur N, V et Z en décimal.
- Cycles : le NMOS et le 65C02 diffèrent sur quelques modes (`jmp (abs)`, lectures indexées en bascule
  de page, `adc`/`sbc` décimaux). Les mesures de cycles de l'étude (Neo) restent des ordres de grandeur ;
  la mesure définitive se fera sous Phosphoric (étape E6).

## Conclusion
Le code de jeu **se réutilise tel quel** en NMOS : il n'y a rien à réécrire côté instructions, seulement
à retirer la routine de vitesse IIgs. Le travail restant est la HAL (écran, clavier, chargement, son),
déjà identifié par l'étude.
