"""Vérification lancée sur le logiciel compilé (voir .github/workflows/version.yml)."""

import re

import pytest

pytest.importorskip("PyQt6")
pytest.importorskip("ezdxf")

from plan_elec import verification  # noqa: E402
from plan_elec.version import VERSION  # noqa: E402


def test_verification_reussie(app, tmp_path):
    journal = tmp_path / "journal.txt"
    assert verification.verifier(str(journal)) == 0, journal.read_text(encoding="utf-8")


def test_verification_signale_une_erreur(app, tmp_path, monkeypatch):
    monkeypatch.setattr("plan_elec.gui.soutien.IMAGE", tmp_path / "absente.png")
    journal = tmp_path / "journal.txt"
    assert verification.verifier(str(journal)) == 1
    assert "absente.png" in journal.read_text(encoding="utf-8")


def test_version_dans_le_titre(f):
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)
    assert VERSION in f.windowTitle()
