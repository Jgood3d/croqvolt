"""Bouton « Buy me a coffee » : présent, avec son image, et ouvre la bonne page."""

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402

from plan_elec.gui import soutien  # noqa: E402


def test_bouton_et_menu_ouvrent_kofi(f, monkeypatch):
    urls = []
    monkeypatch.setattr(soutien.QDesktopServices, "openUrl", lambda url: urls.append(url.toString()))
    bouton = f.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
    assert isinstance(bouton, soutien.BoutonCafe)
    assert not bouton.icon().isNull() and bouton.text() == ""
    bouton.click()
    f.act_soutien.trigger()
    assert urls == ["https://ko-fi.com/jb3dlaser"] * 2


def test_bouton_sans_image(app, monkeypatch, tmp_path):
    monkeypatch.setattr(soutien, "IMAGE", tmp_path / "absente.png")
    assert soutien.BoutonCafe().text() == "☕"
