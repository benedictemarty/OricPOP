"""E6.1 : le SURE d'origine (code 6502 NMOS réadressé) s'exécute sous Phosphoric et produit les listes de la référence."""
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
_absent = not (Path(ph.EMU).exists() and shutil.which("64tass") and (POP_NEO / "build/asm/FRAMEADV.asm").exists())
pytestmark = pytest.mark.skipif(_absent, reason="Phosphoric, 64tass ou build/asm de Neo6502POP absent")
if not _absent:
    import relocate_oric as ro  # noqa: E402
    sys.path.insert(0, str(POP_NEO / "tools"))
    from popdata import level as lvlmod, room  # noqa: E402
    import roomtest_build as rb  # noqa: E402

SYMBOLES = ["VisScrn", "SCRNUM", "level", "BGset1", "KidScrn", "bgX", "bgY", "bgIMG", "bgOP", "fgX", "fgY", "fgIMG",
            "fgOP", "midX", "midY", "midIMG", "midOP", "midOFF", "maxback", "maxfore", "maxmid"]
ROUTINES = {"GETSCRNS": "CTRLSUBS", "ZEROLSTS": "GRAFIX", "SURE": "FRAMEADV"}


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


def lire(e, adr, n):
    return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))


def executer(modules, niveau, salle, data, inits=False):
    sym = modules["CTRLSUBS"][2]
    d = Path(tempfile.mkdtemp(prefix="sure-"))
    lignes = [f"POP_{s} = ${sym[s]:04x}" for s in SYMBOLES if s in sym and s not in ("maxback", "maxfore", "maxmid")]
    lignes += [f"POP_{r} = ${modules[m][2][r]:04x}" for r, m in ROUTINES.items()]
    lignes.append(f"POP_SETINITIALS = ${modules['SUBS'][2]['SETINITIALS']:04x}")
    (d / "symboles.inc").write_text("\n".join(lignes) + "\n")
    niv = d / "niveau.bin"
    # niveau après SETINITIALS (portes, dalles, fioles) : la routine d'origine est dans SUBS, pas encore portée ;
    # on utilise la même fonction que Neo6502POP (réplique Python de la règle d'origine)
    niv.write_bytes(__import__("popdata").LEVELS_DIR.joinpath(f"LEVEL{niveau}").read_bytes() if inits else rb.initialised_level(niveau))
    binf, lab = ph.assembler(ROOT / "tests/sure_test.s",
                             [f"LEVELNO={niveau}", f"SCRN={salle}", f"BGSET={data.bgset1[niveau]}", f"INITS={int(inits)}"], include=d)
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    try:
        zero = d / "zero.bin"                       # RAM à zéro comme dans l'émulateur Neo (celle de l'Oric démarre
        zero.write_bytes(bytes(0x9C00))             # avec un motif) : les « valeurs périmées » de SURE en dépendent
        e.cmd(f"load-mem {zero} 400")
        for nom, (adr, octets, _) in modules.items():
            e.cmd(f"load-mem {ro.SORTIE / (nom + '.bin')} {adr:X}")
        e.cmd(f"load-mem {niv} {ro.DONNEES['blueprnt']:X}")
        e.cmd(f"load-mem {binf} 9F00")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        e.cmd("continue")
        stop = e.attendre("EVT stopped")
        c = int(re.search(r"cycles=(\d+)", stop).group(1))
        def tab(nom, n):
            return lire(e, sym[nom], n)
        mb, mf, mm = 80, 80, 40   # tailles lues, au-delà de ce qu'une salle utilise
        res = {}
        for g, (x, y, i, o), taille in (("back", ("bgX", "bgY", "bgIMG", "bgOP"), mb), ("fore", ("fgX", "fgY", "fgIMG", "fgOP"), mf),
                                        ("mid", ("midX", "midY", "midIMG", "midOP"), mm)):
            t = [tab(k, 200) for k in (x, y, i, o)]
            n = t[0][0]
            res[g] = [(t[2][k], t[0][k], t[1][k], t[3][k]) for k in range(1, n + 1)]
        offs = lire(e, sym["midOFF"], 40)
        res["mid"] = [(img, x, y, op, offs[k + 1]) for k, (img, x, y, op) in enumerate(res["mid"])]
        return res, c
    finally:
        e.fin()


@pytest.mark.parametrize("niveau,salle", [(1, 1), (1, 3), (4, 5)])
def test_sure_d_origine_sous_phosphoric(modules, niveau, salle):
    data = room.Data()
    res, cycles = executer(modules, niveau, salle, data)
    ref = room.build_lists(niveau, salle, data)
    assert res["back"] == [(e.image, e.x, e.y, e.op) for e in ref.back]
    assert res["fore"] == [(e.image, e.x, e.y, e.op) for e in ref.fore]
    assert res["mid"] == [(e.image, e.x, e.y, e.op, e.offset) for e in ref.mid]
    assert 0 < cycles < 400_000


def test_toutes_les_salles(modules):
    """Les 336 salles : listes bg, mid et fore identiques à la référence (même lecture que ci-dessus)."""
    data = room.Data()
    fautes = []
    for niveau in range(1, 15):
        for salle in range(1, 25):
            res, _ = executer(modules, niveau, salle, data)
            ref = room.build_lists(niveau, salle, data)
            if (res["back"] != [(e.image, e.x, e.y, e.op) for e in ref.back]
                    or res["fore"] != [(e.image, e.x, e.y, e.op) for e in ref.fore]
                    or res["mid"] != [(e.image, e.x, e.y, e.op, e.offset) for e in ref.mid]):
                fautes.append((niveau, salle))
    assert fautes == []


def test_chaine_complete_avec_setinitials_d_origine(modules):
    """Niveau BRUT + SETINITIALS d'origine + GETSCRNS + SURE : listes identiques à la référence pour les salles
    atteignables (1 à INFO[0]-1) des 14 niveaux, sans la réplique Python de l'état de départ."""
    data = room.Data()
    fautes, vues = [], 0
    for niveau in range(1, 15):
        n = lvlmod.load(niveau).raw[lvlmod.OFF_INFO]
        for salle in range(1, n):
            res, _ = executer(modules, niveau, salle, data, inits=True)
            ref = room.build_lists(niveau, salle, data)
            vues += 1
            if (res["back"] != [(e.image, e.x, e.y, e.op) for e in ref.back]
                    or res["fore"] != [(e.image, e.x, e.y, e.op) for e in ref.fore]
                    or res["mid"] != [(e.image, e.x, e.y, e.op, e.offset) for e in ref.mid]):
                fautes.append((niveau, salle))
    assert fautes == [] and vues > 250