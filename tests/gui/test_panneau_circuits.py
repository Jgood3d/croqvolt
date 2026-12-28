import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from plan_elec.domaine import PointElectrique  # noqa: E402
from plan_elec.gui.panneau_circuits import C_CALIBRE, C_LIAISON, C_POINTS, C_SECTION, C_USAGE  # noqa: E402


@pytest.fixture
def circuits(f):
    for i in range(9):
        f.piece_active.electricite.append(PointElectrique("prise_simple", (0.4 * i, 0.1), "P", circuit_id="C1"))
    f.piece_active.electricite.append(PointElectrique("point_lumineux", (2, 2), "L", 2.5, "L1"))
    f.appliquer_etat((f.projet, 0))
    f.vues.setCurrentWidget(f.panneau_circuits)
    return f.panneau_circuits


def _choisir(panneau, ligne, col, valeur):
    champ = panneau.table.cellWidget(ligne, col)
    champ.setCurrentIndex(champ.findData(valeur))
    champ.activated.emit(champ.currentIndex())


def _donnees(panneau, ligne):
    return tuple(panneau.table.cellWidget(ligne, c).currentData() for c in (C_USAGE, C_CALIBRE, C_SECTION))


def test_reglages_alertes_et_annulation(f, circuits):
    assert circuits.table.rowCount() == 2 and circuits.nb_alertes == 0
    assert _donnees(circuits, 0) == ("", 20, 2.5) and _donnees(circuits, 1) == ("", 16, 1.5)
    _choisir(circuits, 0, C_USAGE, "prises_16")
    assert _donnees(circuits, 0) == ("prises_16", 16, 1.5)
    assert circuits.table.item(0, C_POINTS).text() == "9 / 8"
    assert "9 points pour 8" in circuits.lbl_alertes.text() and "⚠ 1" in f.vues.tabText(2)
    _choisir(circuits, 0, C_CALIBRE, 32)
    assert circuits.nb_alertes == 2 and f.isWindowModified()
    f.annuler()
    f.annuler()
    assert _donnees(circuits, 0) == ("", 20, 2.5) and "⚠" not in f.vues.tabText(2)


def test_choisir_la_valeur_en_place_ne_modifie_rien(f, circuits):
    f.marquer_enregistre(None)
    _choisir(circuits, 0, C_CALIBRE, 20)
    _choisir(circuits, 0, C_USAGE, "")
    assert not f.est_modifie and not f.historique.peut_annuler


def test_saisie_de_la_liaison_et_de_la_marge(f, circuits, messages):
    champ = circuits.table.cellWidget(0, C_LIAISON)
    champ.setFocus()
    QTest.keyClicks(champ, "12,5")
    QTest.keyClick(champ, Qt.Key.Key_Return)
    assert f.projet.circuits["C1"].liaison == 12.5
    assert circuits.table.cellWidget(0, C_LIAISON) is champ  # la ligne n'est pas recréée
    champ.setText("abc")
    assert not f.valider_saisie_en_cours()
    assert "pas un nombre" in messages[-1] and champ.text() == "12,5"
    # Un seul champ peut être en cours de frappe à la fois.
    champ.setText("")
    assert f.valider_saisie_en_cours()
    circuits.t_marge.setText("0")
    assert f.valider_saisie_en_cours()
    assert f.projet.circuits["C1"].liaison is None and f.projet.marge_cable == 0


def test_tableau_suit_les_points_et_les_noms(f, circuits):
    f.piece_active.electricite.pop()
    f.onglets[0].txt_nom.setText("Séjour")
    f.onglets[0].appliquer()
    assert circuits.table.rowCount() == 1 and circuits.bilans[0].pieces == ["Séjour"]


def test_colonnes_utiles_visibles_sans_defiler(f, circuits):
    from plan_elec.gui.panneau_circuits import C_TOTAL

    QTest.qWait(100)
    table = circuits.table
    assert table.columnViewportPosition(C_TOTAL) + table.columnWidth(C_TOTAL) <= table.viewport().width()


def test_placer_sur_le_plan_montre_le_plan(f, circuits):
    f.tabs.setCurrentWidget(f.onglets[2])
    f.onglets[2].btn_placer.click()
    assert f.vues.currentWidget() is f.panneau_plan
