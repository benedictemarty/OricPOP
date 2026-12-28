"""Écran titre et menu (src/titre.s) : POP.TAP -> POP/MENU.BIN -> POP/BOOT.BIN, avec le niveau choisi."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo", "bin2tap")
import boot_oric as bo  # noqa: E402
import relocate_oric as ro  # noqa: E402
import titre_oric as to  # noqa: E402
from popdata import LEVELS_DIR  # noqa: E402

TABLE = Path(bo.ph.ROM).read_bytes()[0xFF78 - 0xC000:][:64]          # table des touches de la ROM : [colonne][ligne]
TOUCHES = {nom: (TABLE.index(code) // 8, 1 << TABLE.index(code) % 8)
           for nom, code in (("haut", 11), ("bas", 10), ("gauche", 8), ("droite", 9), ("espace", 32), ("return", 13))}
MENU, PAS, LIGNES = 154, 9, 5      # première ligne du menu, hauteur et nombre de ses lignes


@pytest.fixture(scope="module")
def jeu():
    """(tap, clé, étiquettes du titre)."""
    chargeur = bo.ph.assembler(ROOT / "src/boot.s", ["FIN=0"])[1]
    return (*bo.fabriquer(1), to.segments(1, chargeur)[1])


class Titre:
    def __init__(self, jeu):
        tap, cle, self.lab = jeu
        self.e = bo.ph.Emu(cle, extra=["--tape", str(tap), "--fast-load"])
        assert self.e.tourner(60_000_000, lambda: self.lire(0xBFDF, 1) == bytes((30,)) and self.lire(0x0600, 1) == b"\x78"), "pas d'écran titre"
        self.e.tourner(500_000)

    def lire(self, adr, n):
        return b"".join(bytes.fromhex(self.e.cmd(f"read {a:X} {min(0x1000, adr + n - a):X}")[3:].replace(" ", "")) for a in range(adr, adr + n, 0x1000))

    def var(self, nom):
        return self.lire(self.lab[nom], 1)[0]

    def touche(self, nom):
        """Un appui puis un relâchement, posés dans la matrice du clavier juste avant sa lecture (`touches`)."""
        colonne, bit = TOUCHES[nom]
        ident = re.search(r"id=(\d+)", self.e.cmd(f"break {self.lab['touches']:X}")).group(1)
        for v in (bit, 0):
            self.e.cmd("continue")
            self.e.attendre("EVT stopped")
            self.e.cmd(f"write {self.lab['kb_mat'] + colonne:X} {v:X}")
            if v and nom in ("espace", "return") and not self.var("sel") and not self.var("page"):
                break                  # JOUER : le programme s'en va, il n'y aura pas de relâchement
        else:
            self.e.cmd("continue")
            self.e.attendre("EVT stopped")
        self.e.cmd(f"unbreak {ident}")

    def ligne_inverse(self):
        """Numéros des lignes du menu affichées en vidéo inverse."""
        return [k for k in range(LIGNES) if self.lire(0xA000 + (MENU + PAS * k) * 40 + 15, 1)[0] & 0x80]

    def textes(self):
        """Les lignes du menu, relues à l'écran d'après la police."""
        police = to.police()
        formes = {bytes(v & 0x3F for v in police[8 * k:8 * k + 8]): chr(32 + k) for k in range(95, -1, -1)}
        ecran = self.lire(0xA000 + MENU * 40, PAS * LIGNES * 40)
        return ["".join(formes[bytes(ecran[(PAS * k + y) * 40 + c] & 0x3F for y in range(8))] for c in range(1, 39)).strip() for k in range(LIGNES)]


@pytest.fixture()
def titre(jeu):
    t = Titre(jeu)
    yield t
    t.e.fin()


def test_le_titre_affiche_l_image_et_le_prince_court(titre):
    img = to.image()
    def ecran():
        return titre.lire(0xA000, 8000)
    a = ecran()
    assert a[:104 * 40] == img[:104 * 40]                     # décor intact
    assert all(a[y * 40] == img[y * 40] for y in range(200))  # colonne des couleurs intacte
    course = set()
    for _ in range(80):                                       # une traversée et demie
        titre.e.tourner(80_000)
        e = ecran()
        assert e[:104 * 40] == img[:104 * 40] and e[148 * 40:152 * 40] == img[148 * 40:152 * 40]
        assert all(e[y * 40] == img[y * 40] for y in range(200))
        course.add(e[104 * 40:148 * 40])
    assert len(course) > 20


def test_lune_et_minarets_d_une_seule_couleur():
    """Titre jaune ; la lune (cases 2 à 7) et les minarets (12, 21 à 23, 37 et 38) sont en bleu ciel du haut en bas."""
    img = to.image()
    def encres(y):
        c, sortie = 7, []
        for v in img[y * 40:y * 40 + 40]:
            c = v if v < 8 else c
            sortie.append((c, v & 0x3F if v & 0x40 else 0))
        return sortie
    for y in range(47, 104):
        l = encres(y)
        assert all(l[c][0] == 6 for c in (*range(2, 8), 37, 38)), y
        assert y < 58 or all(e == 6 for e, _ in l), y
    for y in range(4, 58):
        assert all(e == 3 for e, v in encres(y)[14:36] if v), y


def test_menu_choix_niveau_musique_commandes(titre):
    assert titre.ligne_inverse() == [0]
    titre.touche("haut")
    assert titre.var("sel") == 4 and titre.ligne_inverse() == [4]
    titre.touche("haut")
    assert titre.var("sel") == 3 and titre.ligne_inverse() == [3]
    titre.touche("espace")
    assert titre.var("page") == 1 and titre.ligne_inverse() == []
    titre.touche("espace")
    assert titre.var("page") == 0
    for _ in range(3):                                        # à propos, jouer, niveau
        titre.touche("bas")
    assert titre.var("sel") == 1
    titre.touche("gauche")
    assert titre.var("niveau") == 14
    titre.touche("droite")
    titre.touche("droite")
    assert titre.var("niveau") == 2
    titre.touche("bas")
    titre.touche("return")
    assert titre.var("son") == 0 and titre.lire(ro.MUET, 1) == b"\xA5"      # le jeu et les scènes le lisent
    psg = dict(kv.split("=") for kv in titre.e.cmd("peek psg").split()[1:] if kv.startswith("r"))
    assert (psg["r8"], psg["r9"], psg["r10"]) == ("00", "00", "00")


def test_la_musique_joue_les_periodes_attendues(titre):
    attendues = {int.from_bytes(v[k:k + 2], "little") for v in to.musique()[:1] for k in range(0, len(v) - 4, 4)}
    vues = set()
    for _ in range(30):
        titre.e.tourner(150_000)
        psg = dict(kv.split("=") for kv in titre.e.cmd("peek psg").split()[1:] if kv.startswith("r"))
        periode = int(psg["r1"], 16) * 256 + int(psg["r0"], 16)
        if periode not in attendues:                           # arrêt entre les écritures des deux octets de la période : on relit juste après
            for _ in range(60):
                titre.e.cmd("step")
                titre.e.attendre("EVT stopped")
            psg = dict(kv.split("=") for kv in titre.e.cmd("peek psg").split()[1:] if kv.startswith("r"))
            periode = int(psg["r1"], 16) * 256 + int(psg["r0"], 16)
        vues.add(periode)
        assert psg["r7"] == "5C"
    assert len(vues) > 3 and vues <= attendues


def test_a_propos(titre):
    """Dernière ligne du menu : version (celle du fichier VERSION), auteur du jeu, auteur du portage ; ESPACE revient au menu."""
    menu = titre.textes()
    assert menu[0] == "JOUER" and menu[3:] == ["COMMANDES", "A PROPOS"]
    titre.touche("haut")
    titre.touche("return")
    assert titre.var("page") == 2 and titre.ligne_inverse() == []
    version = (ROOT / "VERSION").read_text().strip()
    assert titre.textes() == [f"ORICPOP, VERSION {version}", "D'APRES PRINCE OF PERSIA", "DE JORDAN MECHNER (APPLE II, 1989)",
                              "PORTAGE ORIC ATMOS + LOCI : BMARTY", "ESPACE : RETOUR"]
    titre.touche("espace")
    assert titre.var("page") == 0 and titre.ligne_inverse() == [4] and titre.textes() == menu


@pytest.mark.parametrize("niveau", (1, 4, 14))
def test_jouer_lance_le_niveau_choisi(titre, niveau):
    modules = ro.construire()
    s = lambda n: bo.co.symbole(modules, n)
    if niveau > 1:
        titre.touche("bas")
        while titre.var("niveau") != niveau:
            titre.touche("droite" if niveau < 8 else "gauche")
        titre.touche("haut")
    titre.touche("espace")
    depart = (LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 64]
    pret = lambda: titre.lire(0xC000, 1) == b"\x4C" and titre.lire(s("level"), 1)[0] == niveau and titre.lire(s("VisScrn"), 1)[0] == depart
    assert titre.e.tourner(120_000_000, pret)
    titre.e.tourner(3_000_000)                                # la page zéro est partagée avec le dessin : on attend un instant où elle est lisible
    assert titre.e.tourner(4_000_000, pret) and titre.lire(0xBFDF, 1) == bytes((30,))
    assert titre.lire(ro.CHOIX, 1)[0] != niveau               # choix oublié : la mort ou une nouvelle partie n'y reviennent pas


def test_niveau_1_histoire_passee_par_une_touche(titre):
    """JOUER au niveau 1 : le premier texte, avec sa musique ; RETURN mène tout de suite au jeu."""
    import scenes_oric as sc
    ecran = sc.texte(1)[0][0][1]
    titre.touche("espace")
    assert titre.e.tourner(30_000_000, lambda: titre.lire(0xA000, 8000) == ecran), "pas de texte"
    titre.e.tourner(1_500_000)
    psg = dict(kv.split("=") for kv in titre.e.cmd("peek psg").split()[1:] if kv.startswith("r"))
    assert psg["r7"] == "71" and int(psg["r9"], 16) > 0
    titre.e.cmd("keys \\n")
    level = bo.co.symbole(ro.construire(), "level")
    assert titre.e.tourner(15_000_000, lambda: titre.lire(0xC000, 1) == b"\x4C" and titre.lire(level, 1) == b"\1")


def test_niveau_1_histoire_complete(titre):
    """Sans toucher au clavier : texte 1, scène du vizir, texte 2, niveau 1."""
    import scenes_oric as sc
    level = bo.co.symbole(ro.construire(), "level")
    vizir = (bo.co.CLE / "POP/SC90.BIN").read_bytes()
    lire = lambda: titre.lire(0xA000, 8000)
    titre.touche("espace")
    for quoi in (lambda: lire() == sc.texte(1)[0][0][1], lambda: lire()[:40 * 60] in vizir, lambda: lire() == sc.texte(2)[0][0][1],
                 lambda: titre.lire(0xC000, 1) == b"\x4C" and titre.lire(level, 1) == b"\1"):
        assert titre.e.tourner(45_000_000, quoi)


def test_jeu_absent_message_puis_demarrage(jeu, titre):
    """BOOT.BIN manque au moment de JOUER : message à l'écran, puis le jeu démarre quand le fichier revient."""
    fichier, cache = jeu[1] / "POP/BOOT.BIN", jeu[1] / "POP/BOOT.ABS"
    fichier.rename(cache)
    try:
        titre.touche("espace")
        ligne = lambda: titre.lire(0xA000 + (MENU + PAS) * 40, 40)
        avant = ligne()
        assert titre.e.tourner(5_000_000, lambda: ligne() != avant)
        chargement = ligne()
        assert titre.e.tourner(5_000_000, lambda: ligne() != chargement) or chargement != avant
        assert titre.lire(0xC000, 1) != b"\x4C"
        cache.rename(fichier)
        assert titre.e.tourner(120_000_000, lambda: titre.lire(0xC000, 1) == b"\x4C")
    finally:
        if cache.exists():
            cache.rename(fichier)
