#!/usr/bin/env python3
"""E15-6 : scènes de la princesse (US-017). Le code d'origine (PLAYCUT, module SUBS) est exécuté dans l'émulateur, sans dessin ; ses listes de
dessin sont relevées image par image, puis composées ici sur le décor de la chambre et réduites pour l'Oric. Chaque scène devient un petit
programme lu sur la clé (src/scene.s), comme l'épilogue. Usage : python3 tools/scenes_oric.py SCENE ETAT DOSSIER (aperçu en PNG)."""
import functools
import hashlib
import re
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import construire as co  # noqa: E402
import images_oric as io  # noqa: E402
import musique_oric as mu  # noqa: E402
import neo  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
from popdata import imgtab, room  # noqa: E402

# minutes restantes (BCD) qui donnent chaque état du sablier (getglass)
MINUTES = {3: 0x60, 4: 0x40, 5: 0x20, 6: 0x10, 7: 0x05}
LISTES = {"bg": ("X", "Y", "IMG", "OP"), "mid": ("X", "OFF", "Y", "IMG", "OP", "TYP", "TAB", "CU", "CD", "CL", "CR"), "fg": ("X", "Y", "IMG", "OP")}


def modules_origine():
    """Modules d'origine sans aucun détour : le code des scènes est à la place de src/regles.s."""
    garde = dict(ro.DETOURS)
    try:
        ro.DETOURS.clear()
        return ro.construire()
    finally:
        ro.DETOURS.update(garde)


def relever(modules, scene, etat):
    """[{"SPEED", "sable" (état du sablier ou None), "bg", "mid", "fg"}] pour chaque image de la scène."""
    subs = modules["SUBS"][2]
    s = {n: co.symbole(modules, n) for n in ("soundon", "level", "MinLeft", "SPEED", "GlassState", "KidPosn", "ShadPosn")}
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    d = Path(tempfile.mkdtemp(prefix="scene-"))

    def lire(adr, n):
        return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))

    def poser(adr, octets):
        (d / "x.bin").write_bytes(bytes(octets))
        e.cmd(f"load-mem {d / 'x.bin'} {adr:X}")
    try:
        poser(0, bytes(0x100))
        poser(0x400, bytes(0x9C00))
        e.overlay()
        poser(0xC000, bytes(0x100))                     # boutons de la manette ($C061, $C062) : relâchés
        for adr, octets, _ in modules.values():
            poser(adr, octets)
        adr, octets = ro.stubs()
        octets = bytearray(octets)
        o = ro.STUB_DECALAGES["specialk"]
        octets[o:o + 0x50] = b"\x60" * 0x50              # rien de l'Oric : ni clavier, ni temps
        poser(adr, octets)
        for nom in ("PAUSE", "pburn", "pstars", "pflow", "flashon", "flashoff", "PlaySong"):
            poser(subs[nom], b"\x60")
        for nom in ("drawall", "vblank", "strobe"):        # entrées de la table de sauts de GRAFIX ; matériel de l'Apple II
            poser(subs[nom], b"\x60")
        poser(subs["PAGEFLIP"], b"\x60")
        poser(s["soundon"], b"\0")
        poser(s["level"], b"\1")
        poser(s["MinLeft"], bytes([MINUTES[etat]]))
        poser(co.symbole(modules, "purpleflag"), b"\1")
        p = subs["PLAYCUT"]
        poser(0x200, bytes([0x78, 0xD8, 0xA2, 0xFF, 0x9A, 0xA9, scene, 0x20, p & 255, p >> 8, 0x4C, 0x0A, 0x02]))
        e.cmd("set PC 200")
        e.cmd(f"break {subs['drawall']:X}")
        e.cmd("break 20A")
        airs = [subs[n] for n in ("PlaySong", "PlaySongX", "PlaySongI")]
        for a in airs:
            e.cmd(f"break {a:X}")
        images = []
        while True:
            e.p.stdin.write("continue\n")               # (l'arrêt peut précéder la réponse « OK » : on n'attend que lui)
            e.p.stdin.flush()
            pc = int(re.search(r"pc=\$?([0-9A-Fa-f]+)", e.attendre("EVT stopped")).group(1), 16)
            if pc == 0x20A:
                return images
            if pc in airs:         # un air commence sur l'image en place : A = numéro ; X = images jouées à la place quand le son est coupé
                a, x = (int(re.search(rf"\b{r}=([0-9A-F]+)", e.cmd("regs")).group(1), 16) for r in "AX")
                images[-1]["air"] = (a, 0 if pc == airs[0] else x)
                continue
            im = {n: lire(s[n], 1)[0] for n in ("SPEED", "GlassState", "KidPosn", "ShadPosn")}
            im["sable"] = lire(subs["psandcount"], 1)[0] < 128
            for g, champs in LISTES.items():
                n = lire(co.symbole(modules, g + "X"), 1)[0]
                col = {c: lire(co.symbole(modules, g + c), n + 1)[1:] for c in champs}
                im[g] = [{c: col[c][k] for c in champs} for k in range(n)]
            images.append(im)
    finally:
        e.fin()


# --- décor de la chambre -----------------------------------------------------------------------------------------------------------
DESSINS = neo.POP_NEO / "upstream/Prince-of-Persia-Apple-II/04 Support/DRAZ/SS"


def deplier(p):
    """Écran hires de l'Apple II (8 Ko) d'un fichier PAC (SNGEXPAND d'UNPACK.S) : colonnes de droite à gauche, lignes par adresses
    décroissantes ; $FE, n, v : n fois l'octet v."""
    mem, i, reste, v = bytearray(0x2000), 0, 0, 0
    for col in range(39, -1, -1):
        for tiers in (0x50, 0x28, 0):
            for bloc in range(7, -1, -1):
                for ligne in range(7, -1, -1):
                    if not reste:
                        if p[i] == 0xFE:
                            reste, v, i = p[i + 1] or 256, p[i + 2], i + 3
                        else:
                            reste, v, i = 1, p[i], i + 1
                    mem[ligne * 0x400 + bloc * 0x80 + tiers + col] = v
                    reste -= 1
    return mem


def lignes(mem):
    """192 lignes de 40 octets (7 pixels, bit 0 à gauche)."""
    return [[b & 0x7F for b in mem[(y & 7) * 1024 + (y >> 3 & 7) * 128 + (y >> 6) * 40:][:40]] for y in range(192)]


@functools.lru_cache
def chambre():
    """La chambre vide. Le fichier du jeu (chargé de la disquette) n'est pas dans les sources publiées ; deux dessins préparatoires le donnent :
    ROOM2 (fenêtre, coussins ; la princesse et le vizir à partir de la colonne 13) et HG (le sablier, sans personnage)."""
    room2, hg = (lignes(deplier((DESSINS / f"PAC.{n}").read_bytes())) for n in ("ROOM2", "HG"))
    return [[room2[y][c] if c < 13 or (18 <= c < 22 and 121 <= y < 155) else hg[y][c] for c in range(40)] for y in range(192)]


# --- composition --------------------------------------------------------------------------------------------------------------------
AND, ORA, STA, EOR, MASK = range(5)
TORCHES = ((13, 0, 113), (25, 6, 113))                 # ptorchx, ptorchoff, ptorchy
FLAMMES = (1, 2, 3, 4, 5, 6, 7, 8, 9, 3, 5, 7, 1, 4, 9, 2, 8, 6)       # ptorchflame
SABLE, ETOILES = (0x16, 0x17, 0x18), ((0x62, 0x2A), (0x65, 0x2B), (0x6D, 0x2B), (0x72, 0x2A))


@functools.lru_cache
def tables(scene=1):
    """Tables d'images : 0 à 6 (personnages) et « decor » (la table 6 aussi : elle occupe la place du décor pendant les scènes)."""
    t = {k: {i.index: i for i in imgtab.load(n)} for k, n in io.PERSOS.items()}
    t[5] = t["decor"] = {i.index: i for i in imgtab.load("IMG.CHTAB6.A" if scene == 0 else "IMG.CHTAB6.B")}
    return t


class Ecran:
    """Écran de l'Apple II ; TOUCHE : pixels écrits par une image (les autres sont le décor)."""

    def __init__(self):
        self.mem = [l[:] for l in chambre()]
        self.touche = [[0] * 40 for _ in range(192)]
        self.masques = room.Data().masks

    def copie(self):
        e = Ecran.__new__(Ecran)
        e.mem, e.touche, e.masques = [l[:] for l in self.mem], [l[:] for l in self.touche], self.masques
        return e

    def poser(self, img, x, dec, y, op, haut=0, bas=192, gauche=0, droite=40):
        """LAY : image décalée de DEC pixels ; bit 7 de OP : retournée, bord droit en X."""
        miroir, op = op & 0x80, op & 0x7F
        larg = img.width
        if miroir:
            x -= larg
        for i in range(img.height):
            l = y - i
            if not haut <= l < bas or l < 0:
                continue
            bits = [b >> k & 1 for b in img.row(img.height - 1 - i) for k in range(7)]
            if miroir:
                bits.reverse()
            bits = [0] * dec + bits + [0] * ((7 - dec) % 7)
            for c in range(len(bits) // 7):
                if not (gauche <= x + c < droite and 0 <= x + c < 40):
                    continue
                v = sum(bits[c * 7 + k] << k for k in range(7))
                zone = sum((dec <= c * 7 + k < dec + larg * 7) << k for k in range(7))
                m, t = self.mem[l][x + c], zone
                if op == AND:
                    v = m & (v | ~zone & 0x7F)
                elif op == ORA:
                    v, t = m | v, v
                elif op == EOR:
                    v, t = m ^ v, v
                elif op == MASK:
                    garde = self.masques[v] & 0x7F
                    v, t = m & garde | v, ~garde & 0x7F | v
                else:
                    v = m & ~zone & 0x7F | v
                self.mem[l][x + c] = v
                self.touche[l][x + c] |= t


@functools.lru_cache
def _decor_oric():
    """Le décor réduit à 240 pixels, par diffusion d'erreur comme ceux des niveaux."""
    class Image:
        width, height = 40, 192
        bits = staticmethod(lambda y: [(b >> k & 1, 0) for b in chambre()[y] for k in range(7)])
    return io.reduire(Image, "diffusion")


def reduire(ecran):
    """7 680 octets hires : le décor réduit une fois pour toutes, sauf là où une image a écrit (au seuil, contours nets)."""
    px = [l[:] for l in _decor_oric()]
    for y in range(192):
        for c in range(40):
            t = ecran.touche[y][c]
            if not t:
                continue
            v = ecran.mem[y][c]
            for p in range(6):                         # le pixel p couvre [7p/6, 7(p+1)/6) : p et p+1, dans les proportions (6-p)/7 et (p+1)/7
                poids = ((p, 6 - p), (p + 1, p + 1))
                if any(t >> k & 1 for k, w in poids if w >= 3):
                    px[y][c * 6 + p] = int(sum(w for k, w in poids if v >> k & 1) * 2 >= 7)
    return io.vers_octets(px)


def duree(im):
    """Centièmes de seconde d'une image (PAUSE d'origine)."""
    return 8 + im["SPEED"] // 8


def mettre_en_musique(images, scene):
    """(images, [(début en centièmes, air)]) : comme l'original, la scène attend la fin de chaque air ; les images qu'il joue quand le son est
    coupé sont gardées, et la dernière est répétée (les flammes, les étoiles et le sable bougent encore) s'il en faut davantage."""
    numeros, sortie, airs, t, attente = mu.OUVERTURE if scene == 0 else mu.SCENES, [], [], 0, None
    for k, im in enumerate(images):
        sortie.append(im)
        t += duree(im)
        if im.get("air"):
            airs.append((t, numeros[im["air"][0]]))
            attente = (k + im["air"][1], t + mu.unites(airs[-1][1]) * mu.CENTIEMES)
        if attente and k == attente[0]:
            while t < attente[1]:
                sortie.append(im)
                t += duree(im)
            attente = None
    return sortie, airs


def apparition(images):
    """(image, instant en centièmes) où le sablier apparaît dans la scène d'ouverture."""
    k = next(k for k, im in enumerate(images) if im["bg"])
    return k, sum(map(duree, images[:k]))


def eclairs(ecrans, k):
    """Cinq éclairs (lightning = 5, lightcolor = blanc) à partir de l'image K : un attribut « papier blanc » dans la première case de chaque
    ligne blanchit tout l'écran, une demi-image sur deux."""
    sortie = list(ecrans[:k])
    for cs, ecran in ecrans[k:k + 5]:
        blanc = bytearray(ecran)
        blanc[::40] = bytes([0x17]) * (len(ecran) // 40)
        sortie += [(cs // 2, bytes(blanc)), (cs - cs // 2, ecran)]
    return sortie + list(ecrans[k + 5:])


def composer(images, scene=1):
    """[(centièmes de seconde, écran réduit)] : flammes, étoiles et sable compris (tirage au sort fixe)."""
    import random
    hasard, base = random.Random(6), Ecran()
    flammes, etoiles, sable, sortie = [1, 6], [0] * 4, 0, []
    t = tables(scene)
    for im in images:
        for b in im["bg"]:                             # le sablier, qui reste
            base.poser(t["decor"][b["IMG"]], b["X"], 0, b["Y"], b["OP"])
        for k in range(4):
            if etoiles[k]:
                etoiles[k] -= 1
        if hasard.random() < 10 / 256:
            etoiles[hasard.randrange(4)] = 5 + hasard.randrange(4)
        e = base.copie()
        for k, (x, dec, y) in enumerate(TORCHES):
            flammes[k] = (flammes[k] + 1 + hasard.randrange(17)) % 18
            e.poser(t["decor"][FLAMMES[flammes[k]]], x, dec, y, STA)
        for k, (y, i) in enumerate(ETOILES):
            if etoiles[k]:
                e.poser(t["decor"][i], 2, 0, y, EOR)
        for m in im["mid"]:
            table = m["TAB"] if m["TYP"] & 0x80 else "decor"
            e.poser(t[table][m["IMG"] & 0x7F], m["X"], m["OFF"], m["Y"], m["OP"], m["CU"], m["CD"], m["CL"], m["CR"])
        if im["sable"] and im["GlassState"] < 8:       # FLOW : coupé au niveau du sable tombé
            e.poser(t["decor"][SABLE[sable]], 20, 0, 149, STA, bas=151 - im["GlassState"])
            sable = (sable + 1) % 3
        for f in im["fg"]:
            e.poser(t["decor"][f["IMG"]], f["X"], 0, f["Y"], f["OP"])
        sortie.append((duree(im), reduire(e)))
    return sortie


# --- fichiers de la clé -------------------------------------------------------------------------------------------------------------
TABLE = 0x0800
ETATS = tuple(MINUTES)
# scènes jouées par le jeu (src/main.s) : [(numéro de fichier SS de POP/99SS.BIN et POP/SCSS.BIN, scène, état du sablier, programme suivant)]
# 90 à 92 : le début de l'histoire, un texte, la scène du vizir, un texte ; une touche y mène tout de suite au jeu
SCENES = [(91, "texte", 1, "SC90"), (90, 0, 3, "SC92"), (92, "texte", 2, "BOOT"), *[(10 * s + e, s, e, "BOOT") for s in (1, 2, 3, 8, 4, 5) for e in ETATS], (60, 6, 3, "MENU"), (70, 7, 3, "SC93"), (93, "texte", 3, "FINI")]
# zones redessinées à part, en colonnes et lignes : éclairs, flammes, sablier, étoiles ; le reste forme un seul rectangle par image
REGIONS = ((0, 1, 0, 192), (13, 14, 100, 114), (25, 27, 100, 114), (19, 22, 126, 152), (2, 3, 96, 116))


def _rectangles(avant, apres):
    """[(colonne, ligne, largeur, hauteur)] qui couvrent les différences."""
    lots = {}
    for k in (k for k in range(7680) if avant[k] != apres[k]):
        y, c = divmod(k, 40)
        lots.setdefault(next((n for n, (a, b, h, f) in enumerate(REGIONS) if a <= c < b and h <= y < f), -1), []).append((y, c))
    for cellules in lots.values():
        ys, cs = [y for y, _ in cellules], [c for _, c in cellules]
        yield min(cs), min(ys), max(cs) - min(cs) + 1, max(ys) - min(ys) + 1


def table(images, musique=b"\0"):
    """(table pour scene.s, avec les octets des rectangles sans doublon, et l'écran de départ) des images de composer()."""
    depart = images[0][1]
    avant, tete, rects, places, donnees = depart, bytearray(len(images).to_bytes(2, "little") + bytes(2)), [], {}, bytearray()
    for duree, ecran in images:
        liste = list(_rectangles(avant, ecran))
        tete += bytes([duree, len(liste)])
        for c, y, l, h in liste:
            octets = b"".join(ecran[(y + j) * 40 + c:(y + j) * 40 + c + l] for j in range(h))
            if octets not in places:
                places[octets] = len(donnees)
                donnees += octets
            tete += (0xA000 + y * 40 + c).to_bytes(2, "little") + bytes([l, h]) + b"\0\0"
            rects.append((len(tete) - 2, places[octets]))
        avant = ecran
    for ou, place in rects:
        tete[ou:ou + 2] = (TABLE + len(tete) + place).to_bytes(2, "little")
    tete[2:4] = (TABLE + len(tete) + len(donnees)).to_bytes(2, "little")
    octets = bytes(tete + donnees + musique)
    assert TABLE + len(octets) <= 0xA000, "scène trop longue"
    return octets, depart


def texte(n):
    """([(centièmes, écran)], musique) du texte N (assets/texteN.png) : blanc sur bleu, ou sur rouge pour la victoire, filets jaunes ; il reste 20 secondes."""
    from PIL import Image
    px = Image.open(RACINE / f"assets/texte{n}.png").convert("1").load()
    out = bytearray(0x40 | sum((px[c * 6 + p, y] != 0) << (5 - p) for p in range(6)) for y in range(200) for c in range(40))
    for y in range(200):
        assert out[y * 40] == out[y * 40 + 1] == 0x40, "les cases 0 et 1 sont pour les couleurs"
        out[y * 40] = 0x11 if n == 3 else 0x14          # fond rouge ou bleu
        if y < 12 or y >= 180:
            out[y * 40 + 1] = 3                         # encre jaune
    return [(200, bytes(out))] * 10, mu.partition([(20, mu.OUVERTURE[3 + n])])


def lecteur(numero, suivant):
    """(chargeur, src/scene.s assemblé, ses étiquettes)."""
    binaire, lab = ph.assembler(RACINE / "src/boot.s", ["FIN=1"])
    chargeur = Path(binaire).read_bytes()[:0x100].replace(b"FINI", b"SC%02d" % numero)
    passe = "BOOT" if numero in (90, 91, 92) else suivant
    d = Path(tempfile.mkdtemp(prefix="scene-"))
    (d / "scene.inc").write_text(f'TABLE = {TABLE}\nMUET = {ro.MUET}\nB_NOM = {lab["nom"]}\nB_RELIRE = {lab["relire"]}\nSUIVANT .macro\n .text "{suivant}{passe}"\n .endm\n')
    code, etiquettes = ph.assembler(RACINE / "src/scene.s", [], include=d)
    return chargeur, Path(code).read_bytes(), etiquettes


def programme(numero, images, musique, suivant):
    """(POP/99SS.BIN : le chargeur, POP/SCSS.BIN : la scène)."""
    import boot_oric as bo
    chargeur, code, _ = lecteur(numero, suivant)
    tab, depart = table(images, musique)
    depart += bytes([0x40]) * (8000 - len(depart))     # lignes 192 à 199 d'une scène : noir (la ligne d'état du jeu)
    return chargeur, bo.enregistrements([(0x0600, code), (TABLE, tab), (0xA000, depart)], 0x0600)


def fichiers(cle):
    """Écrit sur la clé les fichiers de toutes les scènes ; gardés dans build/scenes tant que rien de ce dont ils dépendent n'a changé."""
    dossier = RACINE / "build/scenes"
    sources = [Path(__file__), *(RACINE / "tools" / f"{n}.py" for n in ("images_oric", "boot_oric", "musique_oric")),
               *(RACINE / f"assets/texte{n}.png" for n in (1, 2, 3)), *(RACINE / "src" / f"{n}.s" for n in ("scene", "boot", "psg", "clavier"))]
    marque = hashlib.sha1(b"".join(p.read_bytes() for p in sources)).hexdigest()
    noms = [f"{p}{n:02d}.BIN" for n, *_ in SCENES for p in ("99", "SC") if n < 90 or p == "SC"]           # 90 et suivants : lus par le chargeur du titre
    if not (dossier / "marque").exists() or (dossier / "marque").read_text() != marque or not all((dossier / n).exists() for n in noms):
        dossier.mkdir(parents=True, exist_ok=True)
        modules, faites = modules_origine(), {}
        for numero, scene, etat, suivant in SCENES:
            origine = (1 if scene == 3 or (scene == 5 and etat < 7) else scene, etat)       # PlayCut3 = PlayCut1 ; PlayCut5 aussi, tant qu'il reste du temps
            if scene == "texte":
                faites[origine] = texte(etat)
            if origine not in faites:
                images, airs = mettre_en_musique(relever(modules, *origine), scene)
                ecrans, tonnerre = composer(images, scene), None
                if scene == 0:
                    k, tonnerre = apparition(images)
                    ecrans = eclairs(ecrans, k)
                faites[origine] = ecrans, mu.partition(airs, tonnerre)
            chargeur, octets = programme(numero, *faites[origine], suivant)
            if numero < 90:
                (dossier / f"99{numero:02d}.BIN").write_bytes(chargeur)
            (dossier / f"SC{numero:02d}.BIN").write_bytes(octets)
        (dossier / "marque").write_text(marque)
    for n in noms:
        co.ecrire(cle / "POP" / n, (dossier / n).read_bytes())


def apercu(scene, etat, dossier):
    """Une image PNG par image de la scène."""
    from salle_oric import png
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    for k, (_, ecran) in enumerate(composer(relever(modules_origine(), scene, etat), scene)):
        png(ecran, dossier / f"{k:03d}.png")


if __name__ == "__main__":
    apercu(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
