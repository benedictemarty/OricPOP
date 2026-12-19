"""E6.4b-2 : le début de niveau d'origine (SETINITIALS, initialguards, initCDbuf, STARTKID, PrepCut) tourne en NMOS
sur les 14 niveaux et place le prince là où l'INFO du niveau le dit."""
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import phosphoric as ph  # noqa: E402

POP_NEO = Path.home() / "Projets/Neo6502POP"
_absent = not (Path(ph.EMU).exists() and shutil.which("64tass") and (POP_NEO / "build/asm/SUBS.asm").exists())
pytestmark = pytest.mark.skipif(_absent, reason="Phosphoric, 64tass ou build/asm de Neo6502POP absent")
if not _absent:
    import relocate_oric as ro  # noqa: E402
    import salle_oric as so  # noqa: E402
    import images_oric as io  # noqa: E402
    sys.path.insert(0, str(POP_NEO / "tools"))
    import popdata  # noqa: E402
    from popdata import room  # noqa: E402

NOMS = ["level", "NextLevel", "SETINITIALS", "BGset1", "yellowflag", "ShadFace", "gotsword", "ShadID",
        "initialguards", "MinLeft", "SecLeft", "cutorder", "soundon", "initCDbuf", "startkid", "KidScrn",
        "cutscrn", "VisScrn", "PrepCut", "ZEROLSTS", "SURE", "SCRNUM", "genCLS", "bgX", "bgY", "bgIMG",
        "bgOP", "fgX", "fgY", "fgIMG", "fgOP"]
LECTURES = ["KidScrn", "KidFace", "KidX", "KidY", "CharBlockX", "CharBlockY", "VisScrn", "KidStrength", "CharLife"]


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


def symbole(modules, nom):
    vus = {m[2][nom] for m in modules.values() if nom in m[2]}
    assert len(vus) == 1, (nom, vus)
    return vus.pop()


def lire(e, adr, n):
    return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))


def executer(modules, niveau, data, dessin=False):
    d = Path(tempfile.mkdtemp(prefix="start-"))
    (d / "symboles.inc").write_text("".join(f"POP_{n} = ${symbole(modules, n):04x}\n" for n in NOMS))
    brut = d / "brut.bin"
    brut.write_bytes((popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    binf, lab = ph.assembler(ROOT / "tests/start_test.s",
                             [f"LEVELNO={niveau}", f"BGSET={data.bgset1[niveau]}", f"KIDSWORD={0 if niveau == 1 else 1}", f"DRAW={int(dessin)}", "RUN=0",
                              f"ROOMIMG={ro.ROOM_IMG}"],
                             include=d)
    (d / "zero.bin").write_bytes(bytes(0x9C00))
    adr_stubs, oct_stubs = ro.stubs()
    (d / "stubs.bin").write_bytes(oct_stubs)
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    try:
        e.overlay()
        e.cmd(f"load-mem {d / 'zero.bin'} 400")
        for nom, (adr, _, _) in modules.items():
            e.cmd(f"load-mem {ro.SORTIE / (nom + '.bin')} {adr:X}")
        e.cmd(f"load-mem {d / 'stubs.bin'} {adr_stubs:X}")
        e.cmd(f"load-mem {brut} {ro.DONNEES['blueprnt']:X}")
        e.cmd(f"load-mem {binf} 9E00")
        if dessin:     # fichier d'images de la salle de départ, chargé après (le binaire efface $A000-$BFFF)
            info = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 0x40:][:1]
            (d / "images.bin").write_bytes(io.fichier_salle(niveau, info[0], data))
            e.cmd(f"load-mem {d / 'images.bin'} {ro.ROOM_IMG:X}")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        e.cmd("continue")
        stop = e.attendre("EVT stopped")
        cycles = int(re.search(r"cycles=(\d+)", stop).group(1))
        sym = {n: symbole(modules, n) for n in LECTURES}
        if dessin:
            ecran = b"".join(lire(e, a, min(0x1000, 0xA000 + 7680 - a)) for a in range(0xA000, 0xA000 + 7680, 0x1000))
            listes = []          # entrées bg puis fg que le code d'origine a construites : l'oracle les rejoue
            for g in ("bg", "fg"):
                col = {c: symbole(modules, g + c) for c in ("X", "Y", "IMG", "OP")}
                n = lire(e, col["X"], 1)[0]
                v = {c: lire(e, a + 1, n) for c, a in col.items()}
                listes += [(v["IMG"][k] >> 7, v["IMG"][k] & 0x7F, v["X"][k], v["Y"][k], v["OP"][k]) for k in range(n)]
            return ecran, cycles, listes
        return {n: lire(e, a, 1)[0] for n, a in sym.items()}, cycles
    finally:
        e.fin()


@pytest.mark.parametrize("niveau", range(1, 15))
def test_debut_de_niveau(modules, niveau):
    data = room.Data()
    v, cycles = executer(modules, niveau, data)
    info = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 0x40:][:3]   # OFF_INFO + $40
    scrn, bloc, face = info
    assert v["KidScrn"] == scrn and v["VisScrn"] == scrn
    assert (v["CharBlockX"], v["CharBlockY"]) == (bloc % 10, bloc // 10)
    # STARTKID écrit CharFace = INFO ^ $FF ; la séquence « turn » du départ normal le retourne, tandis que les
    # départs spéciaux des niveaux 1 (chute) et 13 (course) le laissent tel quel
    assert v["KidFace"] == (face ^ 0xFF if niveau in (1, 13) else face)
    assert v["CharLife"] == 0xFF
    assert cycles < 400_000


@pytest.mark.parametrize("niveau", [1, 2, 4, 6, 9, 12])
def test_decor_de_la_salle_de_depart_par_les_listes_d_origine(modules, niveau):
    """Niveau brut -> début de niveau d'origine -> ZEROLSTS + SURE d'origine -> `oric_drawall` : l'écran est celui
    de la référence Python de la salle où le prince commence."""
    data = room.Data()
    ecran, cycles, listes = executer(modules, niveau, data, dessin=True)
    salle = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 0x40]
    # le décor est celui des listes d'origine (SURE : validé sur les 336 salles) ; les flammes des torches varient
    # d'une partie à l'autre, d'où l'oracle sur les listes lues en mémoire plutôt que sur la liste de la référence
    images = io.lire_fichier(io.fichier_salle(niveau, salle, data))
    assert ecran == so.rendre(listes, images)
    assert len(listes) > 20
    assert cycles < 1_200_000
