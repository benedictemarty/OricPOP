"""Paquets Prophet : clé USB de la LOCI dans le lecteur web (prophet/lecteur-usb.js, prophet/lecteur.py)."""
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "prophet"))
import lecteur  # noqa: E402

BANC = """
const fs = require('fs'), [bloc, zip, avecZip] = process.argv.slice(2);
const urlMedia = '/files/pop/0/POP.TAP', ecrits = {};
var modem = true, args = ['-r', 'rom', '--loci', '--serial', 'picowifi:Web:web', '--serial-buffer', '32'];
globalThis.location = { search: '' };
const FS = { mkdir() {}, writeFile(n, d) { ecrits[n] = Buffer.from(d).toString('hex'); } };
globalThis.fetch = async u => u.startsWith('/app/')
  ? new Response(JSON.stringify({ versions: [{ files: [{ name: 'POP.TAP' }].concat(avecZip === '1' ? [{ name: 'a.zip' }] : []) }] }))
  : new Response(u === '/files/pop/1/a.zip' ? fs.readFileSync(zip) : '', { status: u === '/files/pop/1/a.zip' ? 200 : 404 });
console.log = console.warn = () => {};
eval(fs.readFileSync(bloc, 'utf8') + ';usbMount(() => process.stdout.write(JSON.stringify({ args, modem, ecrits })))');
"""


def monter(tmp_path, avec_zip):
    if not shutil.which("node"):
        pytest.skip("node absent")
    fichiers = {"POP.TAP": b"\x16" * 40, "POP/0001.BIN": bytes(range(256)) * 20, "../dehors": b"x"}
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        for i, (nom, donnees) in enumerate(fichiers.items()):
            z.writestr(nom, donnees, zipfile.ZIP_DEFLATED if i else zipfile.ZIP_STORED)
    (tmp_path / "banc.js").write_text(BANC)
    r = subprocess.run(["node", str(tmp_path / "banc.js"), str(lecteur.BLOC), str(tmp_path / "a.zip"), avec_zip],
                       capture_output=True, text=True, check=True, timeout=30)
    return fichiers, json.loads(r.stdout)


def test_archive_montee_en_cle_1_sans_modem(tmp_path):
    fichiers, r = monter(tmp_path, "1")
    assert r["args"] == ["-r", "rom", "--loci", "--loci-usb", "/usb"] and r["modem"] is False
    assert r["ecrits"] == {"/usb/" + n: d.hex() for n, d in fichiers.items() if ".." not in n}


def test_paquet_sans_archive_inchange(tmp_path):
    _, r = monter(tmp_path, "0")
    assert "--serial" in r["args"] and "--loci-usb" not in r["args"] and r["modem"] is True and r["ecrits"] == {}


def test_lecteur_modifie_une_seule_fois():
    source = "a\n" + lecteur.AVANT_BLOC + "\nb\n" + lecteur.AVANT_MONTAGE + "\n"
    une = lecteur.modifier(source)
    assert une.count("function usbMount(") == 1 and lecteur.modifier(une) == une
    with pytest.raises(SystemExit):
        lecteur.modifier("autre chose")
