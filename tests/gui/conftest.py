"""Fenêtre réelle, sans affichage ni accès aux préférences de l'utilisateur."""

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from plan_elec.gui.fenetre import FenetrePrincipale  # noqa: E402


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def messages(monkeypatch):
    recus = []
    for nom in ("warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, nom, lambda *a: recus.append(a[2]))
    return recus


@pytest.fixture
def f(app, tmp_path, messages):
    # Réglages isolés : ne pas toucher aux préférences réelles de l'utilisateur.
    reglages = QSettings(str(tmp_path / "reglages.ini"), QSettings.Format.IniFormat)
    reglages.setValue("avertissement_masque", True)
    fenetre = FenetrePrincipale(reglages)
    fenetre.show()
    app.processEvents()
    yield fenetre
    fenetre.marquer_enregistre(None)  # ferme sans question
    fenetre.close()
