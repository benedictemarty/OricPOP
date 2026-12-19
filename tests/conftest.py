"""Les essais créent beaucoup de répertoires temporaires (un par assemblage ou par émulateur) : ils vont tous dans un
répertoire unique, supprimé à la fin de la session, pour ne pas remplir /tmp."""
import shutil
import tempfile

_racine = tempfile.mkdtemp(prefix="oricpop-")
tempfile.tempdir = _racine


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_racine, ignore_errors=True)
