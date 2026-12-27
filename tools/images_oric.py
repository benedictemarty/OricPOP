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

Les fichiers sont lus tels quels dans la mémoire de la LOCI (XRAM), chacun à une adresse fixe (src/loci.s) :
  `0000.BIN` (X_PERSO) : personnages communs à tous les niveaux ; `00CC.BIN` (X_GARDE) : adversaire, CC = jeu d'images + 1 ;
  `NNSS.BIN` (X_SALLE) : décor de la salle SS du niveau NN.
Chacun commence par des répertoires : à 4 x numéro d'image (1 à 127), largeur (octets), hauteur, adresse XRAM des pixels
(16 bits, petit-boutiste) ; hauteur 0 : pas d'image. Puis les pixels : largeur x hauteur octets, lignes de haut en bas, bit 5 = pixel
de gauche, bit 6 à 1 (octet de pixels hires).

Usage : python3 tools/images_oric.py [SORTIE]   (écrit les 336 salles ; défaut : build/images)"""
import functools
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from neo import POP_NEO  # noqa: E402
sys.path.insert(0, str(POP_NEO / "tools"))
from popdata import imgtab, room  # noqa: E402

# plan de la XRAM (mêmes valeurs dans src/loci.s) ; $8000-$81FF (réglages du menu de la LOCI) et $BFFC-$FFFF ne sont pas à nous
X_PERSO, X_MARQUE, X_SALLE, X_GARDE, X_TMP, X_FIN = 0x0000, 0x07FC, 0x8200, 0x9D00, 0xB400, 0xBFFC
MARQUE = b"POP!"
PAGES_PERSO = {0: 0, 1: 2, 2: 4, 4: 6, 6: 8}      # page du répertoire de chaque table commune (la page 7 : table 5, sans images)


def assembler_xram(base, pages, images, marque=None):
    """Contenu à lire en BASE : PAGES pages de répertoires, puis les pixels. IMAGES : [(décalage de l'entrée, largeur, hauteur, octets)]."""
    rep, zone = bytearray(pages * 256), bytearray()
    for entree, larg, haut, octets in images:
        rep[entree:entree + 4] = bytes([larg, haut]) + (base + len(rep) + len(zone)).to_bytes(2, "little")
        zone += octets
    if marque is not None:
        rep[marque:marque + len(MARQUE)] = MARQUE
    return bytes(rep + zone)


def relire_xram(donnees, base, page=0, numeros=range(1, 128)):
    """{numéro: (largeur, hauteur, octets)} du répertoire qui commence à PAGE."""
    sortie = {}
    for k in numeros:
        larg, haut, lo, hi = donnees[256 * page + 4 * k:256 * page + 4 * k + 4]
        if haut:
            a = lo + 256 * hi - base
            sortie[k] = (larg, haut, donnees[a:a + larg * haut])
    return sortie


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


# images réduites au seuil, octet par octet, au lieu de la diffusion : le code d'origine en redessine une partie par-dessus une autre
# (encadrement et porte de sortie, herse) ; la diffusion, qui dépend des pixels voisins, rendait différemment un même motif et
# laissait une trace que l'original n'a pas (tools/rejeu_oric.py, tests/test_rejeu.py)
NETTES = {(0, k) for k in (0x0B, 0x0C, 0x37, 0x43, 0x44, 0x4D, 0x4E, 0x4F, 0x50, 0x6C, 0x6D, 0x6E)}


def images_de_salle(niveau, salle, data=None):
    """Ensemble trié des (table, index) de décor utilisés par la salle (listes bg, mid, fore de SURE), et de ceux qu'elle peut demander
    ensuite : flammes, états d'une herse ou d'une planche branlante."""
    data = data or room.Data()
    images = {(e.image >> 7, e.image & 0x7F) for listes in _etats(niveau, salle, data) for g in (listes.back, listes.mid, listes.fore) for e in g}
    # une torche change de flamme à chaque image : si la salle en a une, il faut les 9 images de flamme
    flammes = {(0, f) for f in FLAMMES}
    if images & flammes:
        images |= flammes
    # une herse monte ou descend : sa position, donc l'image demandée, change à chaque image (voir _images_herse) ;
    # ses images sont visibles dans la liste de départ dès qu'elle est dans la vue (même relevée : son pied)
    planche = _images_planche(data)
    if _a_une_planche(niveau, salle):
        images |= planche              # une planche (case branlante) tremble : une image par état, toutes nécessaires
    herse, bord = _images_herse(data)
    if images & (herse | bord):
        images |= herse
        if images & bord:
            images |= bord
    return sorted(images)


# états que le code d'origine peut donner à une case pendant le jeu (GAMEEQ : numéros des pièces)
VIDE, SOL, PIQUES, PLAQUE_BAS, PLAQUE, FIOLE, BRANLANTE, MIROIR, GRAVATS, PLAQUE_HAUT, TRANCHOIR, OSSEMENTS, EPEE = 0, 1, 2, 5, 6, 10, 11, 13, 14, 15, 18, 21, 22
PLAQUES = (PLAQUE_BAS, PLAQUE, PLAQUE_HAUT)


def _autres_etats(piece, etat):
    """[(pièce, état)] que la case peut prendre, hors ce que traitent _images_herse, _images_planche et FLAMMES."""
    if piece == TRANCHOIR:                       # lames ; bit 7 : taché
        return [(piece, k | t) for k in range(7) for t in (0, 0x80)]
    if piece == PIQUES:
        return [(piece, k) for k in range(10)] + [(piece, 0x80)]
    if piece == FIOLE:                           # bulles ; bue : un sol
        return [(piece, etat & 0xE0 | k) for k in range(9)] + [(SOL, 0), (SOL, 1)]
    if piece == EPEE:
        return [(piece, 0), (piece, 1), (SOL, 0), (SOL, 1)]
    if piece == BRANLANTE:                       # tombée : le vide
        return [(VIDE, 0), (VIDE, 1)]
    if piece == OSSEMENTS:                       # le squelette se lève
        return [(SOL, 0), (SOL, 1)]
    if piece in PLAQUES:                         # enfoncée ou relevée (getobjid)
        return [(PLAQUE_BAS, etat), (PLAQUE, etat), (SOL, 0)]
    return []


def _etats(niveau, salle, data):
    """Listes de dessin de la salle au départ, puis dans les états que ses cases (et celles de ses voisines) peuvent prendre : chaque
    passage donne à toutes les cases leur k-ième autre état. Une planche qui tombe laisse des gravats sur une case de sa colonne."""
    from popdata import level
    brut = level.load(niveau)

    def dessous_d_une_planche(scrn, case):
        """Une planche branlante au-dessus de la case, dans la salle ou dans les deux salles au-dessus ?"""
        for _ in range(3):
            if not scrn:
                return False
            if any(brut.room(scrn).tiles[k].piece == BRANLANTE for k in range(case - 10, -1, -10)):
                return True
            scrn, case = brut.room(scrn).up, 30 + case % 10
        return False

    class Variante(room.Room):
        rang = -1

        def getobjid(self, scrn, y):
            piece, etat = super().getobjid(scrn, y)
            if self.rang < 0 or not scrn:
                return piece, etat
            autres = _autres_etats(piece, etat)
            if piece not in (VIDE, 4, 16, 17, 19, 20) and dessous_d_une_planche(scrn, y):
                autres.append((GRAVATS, 0))
            if (niveau, scrn, y) == (4, 4, 4):       # mirappear : le miroir du niveau 4
                autres += [(MIROIR, k) for k in range(3)]
            return autres[self.rang % len(autres)] if autres else (piece, etat)
    for rang in range(-1, 16):
        v = Variante(data, brut, niveau, salle)
        v.rang = rang
        yield v.build()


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
    """Contenu de POP/NNSS.BIN : deux répertoires de deux pages (BGTAB1, BGTAB2), puis les pixels."""
    data = data or room.Data()
    tables = room.bg_tables(data, niveau)
    images = []
    for table, idx in images_de_salle(niveau, salle, data):
        img = tables[table][idx - 1]
        images.append((512 * table + 4 * idx, img.width, img.height, vers_octets(reduire(img, "seuil" if (table, idx) in NETTES else methode))))
    f = assembler_xram(X_SALLE, 4, images)
    assert len(f) <= X_GARDE - X_SALLE, (niveau, salle, len(f))
    return f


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
    return {(t, k): v for t in (0, 1) for k, v in relire_xram(donnees, X_SALLE, 2 * t).items()}


# tables de personnages communes à tous les niveaux : numéro de table du jeu (0 à 6) -> fichier d'images d'origine
PERSOS = {0: "IMG.CHTAB1", 1: "IMG.CHTAB2", 2: "IMG.CHTAB3", 4: "IMG.CHTAB5", 6: "IMG.CHTAB7"}


# jeu d'images de l'adversaire de chaque niveau (MISC.S `chset`, indexé par le numéro de niveau) -> fichier d'images ;
# les niveaux 13 et 14 (jeu 5) n'ont pas de garde à images
CHSET_NIVEAU = (0, 0, 0, 1, 2, 2, 3, 2, 2, 2, 2, 2, 4, 5, 5)
CHSETS_GARDE = ("IMG.CHTAB4.GD", "IMG.CHTAB4.SKEL", "IMG.CHTAB4.FAT", "IMG.CHTAB4.SHAD", "IMG.CHTAB4.VIZ")


def numero_garde(niveau):
    """CC du fichier POP/00CC.BIN de l'adversaire du niveau (1 si le niveau n'en a pas)."""
    jeu = CHSET_NIVEAU[niveau]
    return jeu + 1 if jeu < len(CHSETS_GARDE) else 1


@functools.lru_cache(maxsize=None)
def fichier_persos(methode="seuil"):
    """Contenu de POP/0000.BIN : les tables PERSOS. Un personnage est réduit au seuil : contours nets."""
    images = [(256 * PAGES_PERSO[t] + 4 * i.index, i.width, i.height, vers_octets(reduire(i, methode)))
              for t, nom in PERSOS.items() for i in imgtab.load(nom)]
    f = assembler_xram(X_PERSO, 10, images, X_MARQUE - X_PERSO)
    assert len(f) <= 0x7FFC, len(f)         # une seule lecture de la LOCI, et rien sur les réglages de son menu ($8000)
    return f


@functools.lru_cache(maxsize=None)
def fichier_garde(numero, methode="seuil"):
    """Contenu de POP/00CC.BIN (CC = NUMERO, 1 à 5) : les images d'un adversaire (table 3 du jeu)."""
    images = [(4 * i.index, i.width, i.height, vers_octets(reduire(i, methode))) for i in imgtab.load(CHSETS_GARDE[numero - 1])]
    f = assembler_xram(X_GARDE, 2, images)
    assert len(f) <= X_TMP - X_GARDE, (numero, len(f))
    return f


def image_perso(table, numero, garde=1):
    """(largeur, hauteur, octets) de l'image NUMERO de la table du jeu (0 à 6), telle que le jeu la trouve en XRAM."""
    if table == 3:
        return relire_xram(fichier_garde(garde), X_GARDE, 0, [numero])[numero]
    return relire_xram(fichier_persos(), X_PERSO, PAGES_PERSO[table], [numero])[numero]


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
