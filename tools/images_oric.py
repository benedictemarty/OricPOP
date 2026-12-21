#!/usr/bin/env python3
"""US-003 : convertisseur des images du jeu d'origine au format C de l'Oric, un fichier par salle.

Format C du prototype : l'écran hires de l'Oric (240 colonnes) reçoit les 192 lignes de l'original SANS
rééchantillonnage vertical, et chaque octet Apple (7 pixels) devient exactement un octet Oric (6 pixels).
Conséquences : une image placée à l'octet X de l'Apple se place à l'octet X de l'Oric (mêmes coordonnées
dans le code d'origine), aucune couture entre blocs superposés (les hauteurs restent entières), et un
bloc de décor de 4 octets reste de 4 octets. Distorsion : l'image est environ 4 % plus large que sur un
écran 4:3 (240x192 pixels de 4/240 sur 3/200), invisible à l'oeil.

Réduction horizontale 7 -> 6 pixels : moyenne par aire, puis
  « seuil » (50 %)          : personnages, contours nets ;
  « diffusion » (Floyd-Steinberg) : décors, dont les ombres sont des trames de points isolés qu'un seuil effacerait.

Fichier d'une salle (`NNSS.BIN`, NN = niveau, SS = salle) :
  octet 0         : nombre d'images n
  n entrées de 6 octets : table (0 = BGTAB1, 1 = BGTAB2), index (1..127), largeur (octets), hauteur,
                    décalage (16 bits, petit-boutiste) des pixels, depuis le début de la zone de données
  zone de données : pour chaque image, largeur x hauteur octets, lignes de haut en bas, bit 5 = pixel de
                    gauche, bit 6 à 1 (octet de pixels hires)

Usage : python3 tools/images_oric.py [SORTIE]   (écrit les 336 salles ; défaut : build/images)"""
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
POP_NEO = Path(os.environ.get("POP_NEO", Path.home() / "Projets/Neo6502POP"))
sys.path.insert(0, str(POP_NEO / "tools"))
from popdata import imgtab, room  # noqa: E402

ENTREE, TAILLE_ENTREE = 1, 6


def pixels(img):
    """Lignes de pixels 0/1 de l'original (7 par octet, bit 7 de palette ignoré), de haut en bas."""
    return [[1 if on else 0 for on, _ in img.bits(y)] for y in range(img.height)]


def couverture(ligne):
    """Réduit une ligne de 7*w pixels à 6*w pixels : part de pixels allumés (0 à 1) de chaque zone."""
    w7 = len(ligne)
    w6 = w7 // 7 * 6
    sortie = []
    for i in range(w6):
        a, b = i * 7 / 6, (i + 1) * 7 / 6
        total = 0.0
        for j in range(int(a), min(w7, int(b) + 1)):
            total += max(0.0, min(b, j + 1) - max(a, j)) * ligne[j]
        sortie.append(total / (b - a))
    return sortie


def reduire(img, methode="seuil"):
    """Lignes de pixels 0/1 de l'image réduite (largeur 6 par octet de l'original, même hauteur)."""
    cov = [couverture(l) for l in pixels(img)]
    if methode == "seuil":
        return [[1 if v >= 0.5 else 0 for v in l] for l in cov]
    h, w = len(cov), len(cov[0])
    sortie = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            v = cov[y][x]
            on = 1 if v >= 0.5 else 0
            sortie[y][x] = on
            e = v - on
            for dx, dy, k in ((1, 0, 7), (-1, 1, 3), (0, 1, 5), (1, 1, 1)):
                if 0 <= x + dx < w and y + dy < h:
                    cov[y + dy][x + dx] += e * k / 16
    return sortie


def vers_octets(lignes):
    """Octets hires (bit 5 à gauche, bit 6 à 1), largeur * hauteur, lignes de haut en bas."""
    w = len(lignes[0]) // 6
    return bytes(0x40 | sum(l[c * 6 + p] << (5 - p) for p in range(6)) for l in lignes for c in range(w))


# images de flamme des torches (GAMEBG torchflame ; l'original en tire une au hasard par torche à chaque trame)
FLAMMES = (0x52, 0x53, 0x54, 0x55, 0x56, 0x61, 0x62, 0x63, 0x64)


CAPACITE = 0xA000 - 0x8E50      # octets réservés au fichier d'images d'une salle (relocate_oric.ROOM_IMG_TAILLE)


def images_de_salle(niveau, salle, data=None, bord_herse=True, avec_planche=True, extras=True):
    """Ensemble trié des (table, index) de décor utilisés par la salle (listes bg, mid, fore de SURE).
    BORD_HERSE : ajoute les 8 images de bord de herse (gate8c) quand la salle a une herse sous une case vide."""
    listes = room.build_lists(niveau, salle, data)
    images = {(e.image >> 7, e.image & 0x7F) for g in (listes.back, listes.mid, listes.fore) for e in g}
    # une torche change de flamme à chaque image : si la salle en a une, il faut les 9 images de flamme
    flammes = {(0, f) for f in FLAMMES}
    if images & flammes:
        images |= flammes
    if not extras:
        return sorted(images)
    # une herse monte ou descend : sa position, donc l'image demandée, change à chaque image (voir _images_herse) ;
    # ses images sont visibles dans la liste de départ dès qu'elle est dans la vue (même relevée : son pied)
    planche = _images_planche(data)
    if avec_planche and _a_une_planche(niveau, salle):
        images |= planche              # une planche (case branlante) tremble : une image par état, toutes nécessaires
    herse, bord = _images_herse(data)
    if images & (herse | bord):
        images |= herse
        if bord_herse and images & bord:
            images |= bord
    return sorted(images)


def _images_herse(data):
    """(images du corps de la herse, images du bord) : le corps (gate8b, pied, tête), le bord (gate8c : herse sous une case vide)."""
    ident = lambda ids: {(i >> 7, i & 0x7F) for i in ids}
    bord = ident(data.t["gate8c"][k] for k in range(8))
    corps = ident([data.t["gate8b"][k] for k in range(8)] + [data.c[k] for k in ("gatebotSTA", "gatebotORA", "gateB1", "gatecmask")])
    return corps, bord


def _images_planche(data):
    """Images d'une planche branlante (LOOSE) : dessus (loosea), dessous (loosed), tranche (looseb)."""
    ids = [data.t["loosea"][k] for k in range(11)] + [data.t["loosed"][k] for k in range(11)] + [data.c["looseb"]]
    return {(i >> 7, i & 0x7F) for i in ids}


def _a_une_planche(niveau, salle):
    """Une planche branlante (LOOSE = 11) est-elle dans la salle ? Au repos elle a l'image d'un sol : seule la case la révèle."""
    from popdata import level
    return any(t.piece == 11 for t in level.load(niveau).room(salle).tiles)


def fichier_salle(niveau, salle, data=None, methode="diffusion"):
    """Contenu du fichier d'images de la salle. Si la salle est trop grosse pour la mémoire (niveau 9 salle 5), on retire
    d'abord les images de bord de herse, puis celles de la planche branlante (elles manqueront quand ces pièces bougent)."""
    data = data or room.Data()
    for bord, planche in ((True, True), (False, True), (False, False)):
        f = _fichier(niveau, salle, data, methode, bord, planche)
        if len(f) <= CAPACITE:
            break
    return f


def _fichier(niveau, salle, data, methode, bord_herse, planche=True):
    tables = room.bg_tables(data, niveau)
    entrees, zone = [], bytearray()
    # d'abord les images de la liste de départ (les décalages d'en-tête de la liste .LST tiennent sur un octet), puis les autres
    base = set(images_de_salle(niveau, salle, data, extras=False))
    tous = images_de_salle(niveau, salle, data, bord_herse, planche)
    for table, idx in sorted(base) + sorted(set(tous) - base):
        img = tables[table][idx - 1]
        octets = vers_octets(reduire(img, methode))
        entrees.append((table, idx, img.width, img.height, len(zone)))
        zone += octets
    tete = bytearray([len(entrees)])
    for table, idx, larg, haut, dec in entrees:
        tete += bytes([table, idx, larg, haut, dec & 0xFF, dec >> 8])
    return bytes(tete + zone)


def fichier_table(nom, methode="seuil"):
    """Fichier d'une table de personnages (IMG.CHTAB1, ...) : octet n, n entrées de 4 octets (décalage 16 bits
    des pixels depuis le début de la zone, largeur, hauteur) pour les images 1 à n, puis les pixels
    (format des images de décor). Un personnage est réduit au seuil : contours nets."""
    images = imgtab.load(nom)
    tete, zone = bytearray([len(images)]), bytearray()
    for img in images:
        tete += bytes([len(zone) & 0xFF, len(zone) >> 8, img.width, img.height])
        zone += vers_octets(reduire(img, methode))
    return bytes(tete + zone)


def lire_table(donnees):
    """Relit fichier_table : {numéro (1 à n): (largeur, hauteur, octets)}."""
    n = donnees[0]
    base = 1 + 4 * n
    sortie = {}
    for k in range(n):
        lo, hi, larg, haut = donnees[1 + 4 * k:5 + 4 * k]
        dec = base + lo + (hi << 8)
        sortie[k + 1] = (larg, haut, donnees[dec:dec + larg * haut])
    return sortie


def lire_fichier(donnees):
    """Relit un fichier de salle : {(table, index): (largeur, hauteur, octets)}."""
    n = donnees[0]
    base = ENTREE + n * TAILLE_ENTREE
    sortie = {}
    for k in range(n):
        table, idx, larg, haut, lo, hi = donnees[ENTREE + k * TAILLE_ENTREE:ENTREE + (k + 1) * TAILLE_ENTREE]
        dec = base + lo + (hi << 8)
        sortie[(table, idx)] = (larg, haut, donnees[dec:dec + larg * haut])
    return sortie


# tables de personnages communes à tous les niveaux : numéro de table du jeu (0 à 6) -> fichier d'images d'origine
PERSOS = {0: "IMG.CHTAB1", 1: "IMG.CHTAB2", 2: "IMG.CHTAB3", 4: "IMG.CHTAB5", 6: "IMG.CHTAB7"}


# jeu d'images de l'adversaire de chaque niveau (MISC.S `chset`, indexé par le numéro de niveau) -> fichier d'images ;
# les niveaux 13 et 14 (jeu 5) n'ont pas de garde à images
CHSET_NIVEAU = (0, 0, 0, 1, 2, 2, 3, 2, 2, 2, 2, 2, 4, 5, 5)
CHSETS_GARDE = ("IMG.CHTAB4.GD", "IMG.CHTAB4.SKEL", "IMG.CHTAB4.FAT", "IMG.CHTAB4.SHAD", "IMG.CHTAB4.VIZ")


CHIFFRE_GARDE = "3789A"        # dossier POP/C<chiffre> des images de l'adversaire, selon le jeu (CHSETS_GARDE) ; 5 : aucun


def chiffre_garde(niveau):
    """Chiffre du dossier des images de l'adversaire du niveau ('3' si le niveau n'en a pas)."""
    jeu = CHSET_NIVEAU[niveau]
    return CHIFFRE_GARDE[jeu] if jeu < len(CHSETS_GARDE) else "3"


def ecrire_garde(dossier, niveau):
    """Écrit POP/C<c>/NNN.IMG et POP/D<c>/NNN.IMG (variante retournée) : les images de l'adversaire du niveau, dans le dossier
    de son jeu (chiffre_garde) ; les autres jeux sont laissés. Rend le nombre de fichiers."""
    jeu = CHSET_NIVEAU[niveau]
    if jeu >= len(CHSETS_GARDE):
        return 0
    c = CHIFFRE_GARDE[jeu]
    sous = Path(dossier) / f"C{c}"
    ret = Path(dossier) / f"D{c}"
    sous.mkdir(parents=True, exist_ok=True)
    ret.mkdir(parents=True, exist_ok=True)
    images = imgtab.load(CHSETS_GARDE[jeu])
    for img in images:
        for d, f in ((sous, fichier_image), (ret, fichier_image_retournee)):
            voulu = f(img)
            fic = d / f"{img.index:03d}.IMG"
            if not fic.exists() or fic.read_bytes() != voulu:
                fic.write_bytes(voulu)
    return len(images)


def fichier_image(img, methode="seuil"):
    """Fichier d'une image de personnage (POP/Cn/NNN.IMG) : largeur, hauteur, puis les pixels (lignes de haut en bas)."""
    return bytes([img.width, img.height]) + vers_octets(reduire(img, methode))


def fichier_image_retournee(img, methode="seuil"):
    """Variante retournée (POP/Dn/NNN.IMG) : chaque ligne lue de droite à gauche, bits des 6 pixels inversés (comme revtab de lay.s)."""
    brut = vers_octets(reduire(img, methode))
    larg = img.width
    inv = [0x40 | sum(((b >> k) & 1) << (5 - k) for k in range(6)) for b in range(128)]
    out = bytearray()
    for r in range(img.height):
        ligne = brut[r * larg:(r + 1) * larg]
        out += bytes(inv[b] for b in reversed(ligne))
    return bytes([img.width, img.height]) + bytes(out)


def ecrire_personnages(dossier):
    """Écrit POP/Cn/NNN.IMG pour chaque image des tables PERSOS ; rend le nombre de fichiers."""
    n = 0
    for table, nom in PERSOS.items():
        sous = Path(dossier) / f"C{table}"
        sous.mkdir(parents=True, exist_ok=True)
        for img in imgtab.load(nom):
            (sous / f"{img.index:03d}.IMG").write_bytes(fichier_image(img))
            retourne = Path(dossier) / f"D{table}"
            retourne.mkdir(parents=True, exist_ok=True)
            (retourne / f"{img.index:03d}.IMG").write_bytes(fichier_image_retournee(img))
            n += 1
    return n


def main():
    sortie = Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "build/images"
    sortie.mkdir(parents=True, exist_ok=True)
    data = room.Data()
    tailles = []
    for niveau in range(1, 15):
        for salle in range(1, 25):
            d = fichier_salle(niveau, salle, data)
            (sortie / f"{niveau:02d}{salle:02d}.BIN").write_bytes(d)
            tailles.append(len(d))
    print(f"{len(tailles)} salles : taille moyenne {sum(tailles) // len(tailles)} octets, "
          f"minimum {min(tailles)}, maximum {max(tailles)}")


if __name__ == "__main__":
    main()
