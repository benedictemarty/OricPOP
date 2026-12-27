"""Tests d'intégrité du projet OricPOP."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WARNING = (
    "⚠️ Avertissement : ce programme est un programme généré par Claude Code "
    "sous la supervision d'un être humain : il a été utilisé pour améliorer, "
    "développer, rendre compatible ou traduire ce logiciel."
)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def test_version_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", (ROOT / "VERSION").read_text().strip())


def test_readme_contains_exact_warning():
    assert WARNING in (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_mentions_current_version():
    version = (ROOT / "VERSION").read_text().strip()
    assert f"`{version}`" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_local_only_docs_are_ignored_and_not_tracked():
    for name in ("CHANGELOG.md", "ROADMAP.md", "changelog.md", "roadmap.md"):
        assert subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode == 0, name
    tracked = git("ls-files").lower().splitlines()
    assert "changelog.md" not in tracked and "roadmap.md" not in tracked


def test_no_ai_mention_outside_readme():
    pattern = re.compile(r"claude|anthropic", re.IGNORECASE)
    for rel in git("ls-files").splitlines():
        path = ROOT / rel
        if rel in ("README.md", "tests/test_project.py") or not path.is_file():
            continue
        try:
            assert not pattern.search(path.read_text(encoding="utf-8")), rel
        except UnicodeDecodeError:
            pass


def test_no_ai_coauthor_in_commits():
    log = git("log", "--format=%an <%ae>%n%B")
    assert not re.search(r"co-authored-by|claude|anthropic", log, re.IGNORECASE)
    for ligne in git("log", "--format=%an <%ae>").splitlines():
        assert ligne == "bmarty <bmarty@mailo.com>"


def test_le_jeu_ne_depend_pas_des_essais():
    """Le jeu se construit sans tests/ : aucun outil n'en importe un module, et src/main.s n'en inclut rien."""
    for chemin in (ROOT / "tools").glob("*.py"):
        texte = chemin.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from) (test_|conftest)|/ \"tests\"\)", texte, re.MULTILINE), chemin.name
    assert "tests/" not in (ROOT / "src/main.s").read_text(encoding="utf-8")


def test_plan_and_agile_documents_exist():
    for rel in ("docs/PLAN.md", "docs/agile/VISION.md", "docs/agile/BACKLOG.md", "docs/agile/DEFINITION_OF_DONE.md",
                "docs/agile/SPRINT-01.md", "docs/agile/SPRINT-02.md", "docs/agile/SPRINT-03.md", "docs/agile/SPRINT-04.md", "docs/agile/SPRINT-05.md", "docs/CARTE.md"):
        assert (ROOT / rel).is_file(), rel
