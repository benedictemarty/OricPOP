"""E6.4a : le SETINITIALS d'origine (SUBS, 6502 NMOS) prépare les 14 niveaux comme la réplique Python de Neo6502POP."""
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
    sys.path.insert(0, str(POP_NEO / "tools"))
    import popdata  # noqa: E402
    from popdata import level as lvlmod  # noqa: E402
    import roomtest_build as rb  # noqa: E402


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


def lire(e, adr, n):
    return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, adr + n - a):X}")[3:].replace(" ", ""))
                    for a in range(adr, adr + n, 0x1000))


def executer(modules, niveau):
    sym = modules["CTRLSUBS"][2]
    d = Path(tempfile.mkdtemp(prefix="init-"))
    lignes = [f"POP_{s} = ${sym[s]:04x}" for s in ("level",)]
    lignes.append(f"POP_SETINITIALS = ${modules['SUBS'][2]['SETINITIALS']:04x}")
    (d / "symboles.inc").write_text("\n".join(lignes) + "\n")
    brut = d / "brut.bin"
    brut.write_bytes((popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    binf, lab = ph.assembler(ROOT / "tests/init_test.s", [f"LEVELNO={niveau}"], include=d)
    (d / "zero.bin").write_bytes(bytes(0x9C00))
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    try:
        e.cmd(f"load-mem {d / 'zero.bin'} 400")
        for nom, (adr, _, _) in modules.items():
            e.cmd(f"load-mem {ro.SORTIE / (nom + '.bin')} {adr:X}")
        e.cmd(f"load-mem {brut} {ro.DONNEES['blueprnt']:X}")
        e.cmd(f"load-mem {binf} 5800")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        e.cmd("continue")
        stop = e.attendre("EVT stopped")
        cycles = int(re.search(r"cycles=(\d+)", stop).group(1))
        return lire(e, ro.DONNEES["blueprnt"], len(brut.read_bytes())), cycles
    finally:
        e.fin()


@pytest.mark.parametrize("niveau", range(1, 15))
def test_setinitials_d_origine(modules, niveau):
    mem, cycles = executer(modules, niveau)
    voulu = rb.initialised_level(niveau)
    brut = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()
    # SETINITIALS d'origine ne traite que les salles 1 à INFO[0]-1 ; la réplique Python traite aussi les salles
    # au-delà (inatteignables dans le jeu) : on ne compare pas leurs blocs, qui doivent rester bruts
    n = brut[lvlmod.OFF_INFO]
    hors = {lvlmod.OFF_BLUESPEC + i for i in range((n - 1) * 30, 720)}
    ecarts = [i for i in range(len(voulu)) if i not in hors and mem[i] != voulu[i]]
    assert all(mem[i] == brut[i] for i in hors), "les salles inatteignables doivent rester telles quelles"
    assert ecarts == [], [(hex(i), mem[i], voulu[i]) for i in ecarts[:10]]
    assert cycles < 200_000
