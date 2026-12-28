import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from plan_elec.domaine import Piece, PointElectrique  # noqa: E402
from plan_elec.gui import actions  # noqa: E402

GAUCHE = Qt.MouseButton.LeftButton


@pytest.fixture
def ens(f):
    f.piece_active.origine = (0.0, 0.0)
    f.piece_active.electricite.append(PointElectrique("tableau_elec", (0.1, 1), "T", 1.5))
    f.projet.pieces.append(Piece("Chambre", 3, 4, electricite=[PointElectrique("prise_simple", (1, 0.1), "P", 0.3, "C1")]))
    f.appliquer_etat((f.projet, 0))
    f.marquer_enregistre(None)
    f.vues.setCurrentWidget(f.panneau_ensemble)
    QTest.qWait(300)
    return f


def _pixel(f, x, y):
    canvas = f.panneau_ensemble.canvas
    px, py = f.panneau_ensemble.ax.transData.transform((x, y))
    r = canvas.device_pixel_ratio
    return QPoint(round(px / r), round(canvas.height() - py / r))


def _glisser(f, a, b, lacher=True):
    canvas, debut, fin = f.panneau_ensemble.canvas, _pixel(f, *a), _pixel(f, *b)
    QTest.mousePress(canvas, GAUCHE, pos=debut)
    QTest.mouseMove(canvas, (debut + fin) / 2)
    QTest.mouseMove(canvas, fin)
    if lacher:
        QTest.mouseRelease(canvas, GAUCHE, pos=fin)


def test_glisser_place_colle_et_calcule_la_liaison(ens):
    chambre = ens.projet.pieces[1]
    assert "Chambre" in ens.panneau_ensemble.lbl_statut.text()
    assert ens.panneau_circuits.bilans[0].liaison is None
    # affichée en attente à x = 7 ; visée un peu à côté de la position collée
    _glisser(ens, (8.5, 2), (6.85, 2.1))
    assert chambre.origine == (5.2, 0.0) and ens.piece_active is chambre
    assert ens.panneau_circuits.bilans[0].liaison > 6
    assert "Toutes les pièces" in ens.panneau_ensemble.lbl_statut.text()
    ens.annuler()
    assert ens.projet.pieces[1].origine is None and not ens.historique.peut_annuler


def test_clic_choisit_double_clic_ouvre(ens):
    canvas = ens.panneau_ensemble.canvas
    QTest.mouseClick(canvas, GAUCHE, pos=_pixel(ens, 8.5, 2))
    assert ens.piece_active.nom == "Chambre" and not ens.est_modifie
    QTest.mouseDClick(canvas, GAUCHE, pos=_pixel(ens, 2.5, 3))
    assert ens.piece_active.nom == "Salon" and ens.vues.currentWidget() is ens.panneau_plan


def test_echap_abandonne_le_deplacement(ens):
    _glisser(ens, (8.5, 2), (7, 2), lacher=False)
    ens.echap()
    QTest.mouseRelease(ens.panneau_ensemble.canvas, GAUCHE, pos=_pixel(ens, 7, 2))
    assert ens.projet.pieces[1].origine is None and not ens.est_modifie


def test_niveau_dans_l_onglet_dimensions(ens):
    dim = ens.onglets[0]
    dim.c_niveau.setCurrentIndex(dim.c_niveau.findData(1))
    dim.c_niveau.activated.emit(dim.c_niveau.currentIndex())
    assert ens.piece_active.niveau == 1
    assert [p.nom for p, _ in ens.panneau_ensemble.dessinees] == ["Chambre"]
    ens.panneau_ensemble.c_niveau.setCurrentIndex(2)
    assert [p.nom for p, _ in ens.panneau_ensemble.dessinees] == ["Salon"]
    ens.annuler()
    assert dim.c_niveau.currentData() == 0


def test_hauteur_d_etage(ens, messages):
    champ = ens.panneau_ensemble.t_etage
    champ.setText("3,1")
    assert ens.valider_saisie_en_cours() and ens.projet.hauteur_etage == 3.1
    champ.setText("0")
    assert not ens.valider_saisie_en_cours() and champ.text() == "3,1" and "entre" in messages[-1]


def test_export_dxf_du_logement(ens, tmp_path, monkeypatch, messages):
    pytest.importorskip("ezdxf")
    monkeypatch.setattr(actions, "choisir_sortie", lambda *a: str(tmp_path / "l.dxf"))
    actions.exporter_dxf_logement(ens)
    assert (tmp_path / "l.dxf").exists() and "Chambre" in messages[-1]
    ens.projet.pieces[0].origine = None
    actions.exporter_dxf_logement(ens)
    assert "Placez d'abord" in messages[-1]
