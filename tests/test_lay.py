"""E6.2 : lay (dessin des personnages : modes, décalage, miroir, découpe), comparé à un oracle Python écrit sur des entiers."""
import random
import re
import shutil
import struct
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import phosphoric as ph  # noqa: E402

pytestmark = pytest.mark.skipif(not (Path(ph.EMU).exists() and shutil.which("64tass")), reason="Phosphoric ou 64tass absent")

COLS, LIGNES = 40, 192
ET, OU, STA, MASQUE = 0, 1, 2, 4


def halo_garde(v):
    """Octet « à garder » du mode masque : tout sauf les pixels de V et leurs voisins immédiats, dans l'octet."""
    v &= 0x3F
    return 0x3F ^ (v | ((v << 1) & 0x3F) | (v >> 1))


def oracle(ecran, img, larg, haut, x, y, sh, op, cl, cr, cu, cd):
    """Écran (liste de 192 lignes de 40 octets) après le dessin, calculé avec des entiers."""
    mem = [list(ecran[i * COLS:(i + 1) * COLS]) for i in range(LIGNES)]
    miroir, mode = bool(op & 0x80), op & 0x7F
    xb = x - larg if miroir else x
    ytop = y + 1 - haut
    for r in range(haut):
        ligne = ytop + r
        if not (max(cu, 0) <= ligne < min(cd, LIGNES)):
            continue
        row = img[r * larg:(r + 1) * larg]
        bits = 0
        for b in row:
            bits = (bits << 6) | (b & 0x3F)
        if miroir:
            bits = int(format(bits, f"0{6 * larg}b")[::-1], 2)
        plein = (1 << (6 * larg)) - 1
        s_full = (bits << 6) >> sh
        a_full = (plein << 6) >> sh
        for k in range(larg + 1):
            col = xb + k
            if not (cl <= col < cr and 0 <= col < COLS):
                continue
            v = ((s_full >> (6 * (larg - k))) & 0x3F) | 0x40
            a = ((a_full >> (6 * (larg - k))) & 0x3F) | 0x40
            s = mem[ligne][col]
            if mode == OU:
                n = s | v
            elif mode == STA:
                n = (s & (a ^ 0x3F)) | v
            elif mode == ET:
                n = s & (v | (a ^ 0x3F))
            else:
                n = (s & (halo_garde(v) | 0x40)) | v
            mem[ligne][col] = n
    return bytes(v for l in mem for v in l)


@pytest.fixture(scope="module")
def session():
    binf, lab = ph.assembler(ROOT / "tests/lay_test.s")
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    e.cmd(f"load-mem {binf} 500")
    e.cmd(f"break {lab['fin']:X}")
    d = Path(tempfile.mkdtemp(prefix="lay-"))
    yield e, lab, d
    e.fin()


def executer(session, ecran, img, larg, haut, x, y, sh, op, cl=0, cr=40, cu=0, cd=192):
    e, lab, d = session
    (d / "ecran.bin").write_bytes(ecran)
    (d / "image.bin").write_bytes(img)
    params = struct.pack("<HBBBBBBBBBB", 0x4100, larg, haut, x, y, sh, op, cl, cr, cu, cd)
    (d / "params.bin").write_bytes(params)
    e.cmd(f"load-mem {d / 'ecran.bin'} A000")
    e.cmd(f"load-mem {d / 'params.bin'} 4000")
    e.cmd(f"load-mem {d / 'image.bin'} 4100")
    e.cmd(f"set PC {lab['debut']:X}")
    c0 = e.cycles()
    e.cmd("continue")
    stop = e.attendre("EVT stopped")
    cycles = int(re.search(r"cycles=(\d+)", stop).group(1)) - c0
    mem = b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, 0xA000 + LIGNES * COLS - a):X}")[3:].replace(" ", ""))
                   for a in range(0xA000, 0xA000 + LIGNES * COLS, 0x1000))
    executer.cycles = cycles
    return mem


def fond(graine):
    r = random.Random(graine)
    return bytes(0x40 | r.randrange(64) for _ in range(LIGNES * COLS))


def image(larg, haut, graine):
    r = random.Random(graine)
    return bytes(0x40 | r.randrange(64) for _ in range(larg * haut))


@pytest.mark.parametrize("op", [OU, STA, ET, MASQUE, OU | 0x80, STA | 0x80, ET | 0x80, MASQUE | 0x80])
@pytest.mark.parametrize("sh", range(6))
def test_modes_et_decalages(session, op, sh):
    larg, haut, x, y = 5, 12, 14, 80
    f, img = fond(op * 10 + sh), image(larg, haut, sh)
    obtenu = executer(session, f, img, larg, haut, x, y, sh, op)
    assert obtenu == oracle(f, img, larg, haut, x, y, sh, op, 0, 40, 0, 192)
    assert obtenu != f, "le test doit dessiner quelque chose"


def test_cas_aleatoires(session):
    """300 cas : tailles, positions (débordements à gauche, à droite, en haut, en bas), modes, miroir, découpes."""
    r = random.Random(2026)
    for n in range(300):
        larg, haut = r.randint(1, 9), r.randint(1, 40)
        x, y = r.randint(0, 46), r.randint(1, 191)
        sh, op = r.randint(0, 5), r.choice([ET, OU, STA, MASQUE]) | r.choice([0, 0x80])
        cl, cr, cu, cd = 0, 40, 0, 192
        if r.random() < 0.5:
            cl, cr = sorted(r.sample(range(0, 41), 2))
            cu, cd = sorted(r.sample(range(0, 193), 2))
        f, img = fond(n), image(larg, haut, n + 1000)
        voulu = oracle(f, img, larg, haut, x, y, sh, op, cl, cr, cu, cd)
        obtenu = executer(session, f, img, larg, haut, x, y, sh, op, cl, cr, cu, cd)
        assert obtenu == voulu, (n, larg, haut, x, y, sh, op, cl, cr, cu, cd)


def test_cout_du_prince(session):
    """Image de la taille du prince (9 octets x 41 lignes) : cycles par mode, normale et retournée."""
    f, img = fond(1), image(9, 41, 2)
    cout = {}
    for nom, op in (("OU", OU), ("STA", STA), ("MASQUE", MASQUE), ("MASQUE retourné", MASQUE | 0x80)):
        executer(session, f, img, 9, 41, 20, 150, 3, op)
        cout[nom] = executer.cycles
    print("cycles lay 9x41 :", cout)
    assert max(cout.values()) < 50_000, cout          # mesuré 25 000 à 44 000 ; budget global 83 000 par image
    assert cout["MASQUE retourné"] > cout["MASQUE"]   # le retournement a un coût


def test_scene_salle_et_personnages():
    """Une vraie salle puis cinq images du prince (décalages, miroir) sous Phosphoric = référence + oracle de lay."""
    import scene_oric as sc
    import salle_oric as so
    mem, cycles = sc.scene(1, 1, sc.PRINCE)
    voulu = so.reference(1, 1)
    tables = sc.io.lire_table(sc.io.fichier_table("IMG.CHTAB1"))
    for nom, num, x, y, sh, op in sc.PRINCE:
        larg, haut, octets = tables[num]
        voulu = oracle(voulu, octets, larg, haut, x, y, sh, op, 0, 40, 0, 192)
    assert mem == voulu
    assert cycles < 900_000
