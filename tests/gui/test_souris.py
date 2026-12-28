"""Gestes de souris réels (événements Qt) sur le plan."""

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from plan_elec.domaine import Ouverture, PointEau, PointElectrique  # noqa: E402

GAUCHE = Qt.MouseButton.LeftButton
MAJ = Qt.KeyboardModifier.ShiftModifier
SANS = Qt.KeyboardModifier.NoModifier


@pytest.fixture
def plan(f):
    """Pièce de 5 x 4 m avec une prise, une douche et une porte."""
    p = f.piece_active
    p.electricite.append(PointElectrique("prise_simple", (2.0, 2.0), label="TV"))
    p.eau.append(PointEau("douche", (4.0, 3.0)))
    p.ouvertures.append(Ouverture("porte_interieure", "sud", 3.0, 0.8))
    f.appliquer_etat((f.projet, 0))
    QTest.qWait(250)  # redessin après mise à la taille
    return f


def _pixel(f, x, y):
    canvas = f.panneau_plan.canvas
    px, py = f.panneau_plan.ax.transData.transform((x, y))
    r = canvas.device_pixel_ratio
    return QPoint(round(px / r), round(canvas.height() - py / r))


def _clic(f, x, y, touche=SANS):
    QTest.mouseClick(f.panneau_plan.canvas, GAUCHE, touche, _pixel(f, x, y))


def _glisser(f, a, b, touche=SANS, lacher=True):
    canvas, fin = f.panneau_plan.canvas, _pixel(f, *b)
    QTest.mousePress(canvas, GAUCHE, touche, _pixel(f, *a))
    QTest.mouseMove(canvas, (_pixel(f, *a) + fin) / 2)
    QTest.mouseMove(canvas, fin)
    if lacher:
        QTest.mouseRelease(canvas, GAUCHE, touche, fin)


def test_clic_selectionne_l_element_et_son_onglet(plan):
    _clic(plan, 4, 3)
    assert plan.tabs.currentWidget() is plan.onglets[3] and plan.onglets[3].liste.currentRow() == 0
    _clic(plan, 2, 2)
    elec = plan.onglets[2]
    assert plan.tabs.currentWidget() is elec and elec.t_label.text() == "TV"
    assert elec.btn_modif.isEnabled() and plan.onglets[3].liste.currentRow() == -1
    assert not plan.historique.peut_annuler  # sélectionner n'est pas modifier
    _clic(plan, 1, 1)
    assert plan.panneau_plan.selection is None and not elec.btn_modif.isEnabled()


def test_glisser_une_prise_l_accroche_au_mur_et_s_annule(plan):
    prise = plan.piece_active.electricite[0]
    _glisser(plan, (2, 2), (1, 0.2))
    assert prise.position == (pytest.approx(1.0, abs=0.051), 0.1)
    assert plan.onglets[2].t_y.text() == "0.1" and plan.est_modifie
    plan.annuler()
    assert plan.piece_active.electricite[0].position == (2.0, 2.0)
    assert not plan.historique.peut_annuler  # un geste = une étape


def test_glisser_hors_du_plan_ramene_au_mur(plan):
    _glisser(plan, (2, 2), (2, 9))
    assert plan.piece_active.electricite[0].position[1] == 3.9


def test_maj_desactive_l_accroche(plan):
    _glisser(plan, (2, 2), (1, 0.23), touche=MAJ)
    assert plan.piece_active.electricite[0].position[1] == pytest.approx(0.23, abs=0.02)


def test_glisser_une_porte_change_de_mur(plan):
    _glisser(plan, (3.4, 0), (0, 2))
    porte = plan.piece_active.ouvertures[0]
    assert porte.mur == "ouest" and porte.position == pytest.approx(1.6, abs=0.051)
    assert plan.tabs.currentWidget() is plan.onglets[1]


def test_echap_et_annuler_pendant_un_geste_ne_modifient_rien(plan):
    _glisser(plan, (2, 2), (1, 1), lacher=False)
    plan.echap()
    QTest.mouseRelease(plan.panneau_plan.canvas, GAUCHE, SANS, _pixel(plan, 1, 1))
    assert plan.piece_active.electricite[0].position == (2.0, 2.0)
    _glisser(plan, (4, 3), (3, 3))
    _glisser(plan, (2, 2), (1, 1), lacher=False)
    plan.annuler()
    QTest.mouseRelease(plan.panneau_plan.canvas, GAUCHE, SANS, _pixel(plan, 1, 1))
    assert plan.piece_active.electricite[0].position == (2.0, 2.0)


def test_placer_plusieurs_elements_puis_echap(plan):
    elec = plan.onglets[2]
    plan.tabs.setCurrentWidget(elec)
    elec.c_type.setCurrentIndex(elec.c_type.findData("interrupteur_simple"))
    elec.btn_placer.click()
    _clic(plan, 1, 3.9)
    _clic(plan, 2, 2)  # sur la prise : ajoute, sans la sélectionner
    ajoutes = plan.piece_active.electricite[1:]
    assert [e.type for e in ajoutes] == ["interrupteur_simple"] * 2
    assert ajoutes[0].position[1] == 3.9 and ajoutes[0].hauteur == 1.1
    assert ajoutes[0].label == "Interrupteur simple"
    plan.echap()
    assert not elec.btn_placer.isChecked()
    _clic(plan, 3, 1)
    assert len(plan.piece_active.electricite) == 3


def test_placer_eau_et_ouverture(plan, messages):
    _, ouv, _, eau = plan.onglets
    plan.tabs.setCurrentWidget(eau)
    eau.btn_placer.click()
    _clic(plan, 1, 0.2)
    assert plan.piece_active.eau[1].position[1] == pytest.approx(0.2, abs=0.051)  # pas d'accroche
    plan.tabs.setCurrentWidget(ouv)
    assert not eau.btn_placer.isChecked()
    ouv.btn_placer.click()
    _clic(plan, 2, 3.95)
    assert plan.piece_active.ouvertures[1].mur == "nord"
    ouv.t_larg.setText("abc")
    _clic(plan, 2, 3.95)
    assert len(plan.piece_active.ouvertures) == 2 and "Largeur" in messages[-1]


def test_zoom_garde_apres_deplacement_et_remis_en_changeant_de_piece(plan):
    ax = plan.panneau_plan.ax
    ax.set_xlim(1, 3.5)
    ax.set_ylim(1, 3)
    plan.panneau_plan.canvas.draw()
    _glisser(plan, (2, 2), (2.5, 2.5))
    assert ax.get_xlim() == (1, 3.5)
    assert plan.piece_active.electricite[0].position == pytest.approx((2.5, 2.5), abs=0.051)
    plan.ajouter_nouvelle_piece()
    assert ax.get_xlim() == (-0.5, 4.5)


def test_formulaire_electricite_n_affiche_que_l_utile(plan):
    elec = plan.onglets[2]
    visible = elec.form.isRowVisible
    assert visible(elec.t_x) and not visible(elec.t_dist_mur) and not visible(elec.c_prov)
    elec.c_mur.setCurrentIndex(elec.c_mur.findData("nord"))
    elec.c_type.setCurrentIndex(elec.c_type.findData("arrivee_alim"))
    assert not visible(elec.t_x) and visible(elec.t_dist_mur) and visible(elec.c_prov)
    elec.ajouter()
    assert plan.piece_active.electricite[-1].position == (1.0, 3.9)
    elec.t_label.setText("Mon texte")
    elec.c_type.setCurrentIndex(0)
    assert elec.t_label.text() == "Mon texte"


@pytest.mark.parametrize("taille", [(1000, 650), (1400, 850), (1900, 1000)])
def test_titres_des_axes_entiers(plan, taille):
    plan.resize(*taille)
    QTest.qWait(300)
    canvas, ax = plan.panneau_plan.canvas, plan.panneau_plan.ax
    for texte in (ax.xaxis.label, ax.yaxis.label, ax.title):
        bb = texte.get_window_extent(canvas.get_renderer())
        assert bb.x0 >= 0 and bb.y0 >= 0
        assert bb.x1 <= canvas.figure.bbox.width and bb.y1 <= canvas.figure.bbox.height
