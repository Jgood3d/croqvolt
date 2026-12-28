import pytest

from plan_elec.domaine import (
    TYPES_ELEC, TYPES_OUVERTURE, MURS, Ouverture, Piece, PointEau, PointElectrique, ProjetLogement,
)

ezdxf = pytest.importorskip("ezdxf")

from plan_elec.exports.dxf import exporter_dxf_logement, exporter_dxf_piece  # noqa: E402


def _lire(chemin):
    doc = ezdxf.readfile(str(chemin))
    assert not doc.audit().has_errors
    return doc


def _calque(doc, nom):
    return [e for e in doc.modelspace() if e.dxf.layer == nom]


def test_piece_complete(tmp_path):
    piece = Piece(
        "Séjour", 6, 5,
        ouvertures=[Ouverture(t, m, 1 + i, 0.8) for i, (t, m) in enumerate(zip(TYPES_OUVERTURE, MURS))],
        electricite=[PointElectrique(t, (1 + i * 0.5, 1), circuit_id="C1") for i, t in enumerate(TYPES_ELEC)],
        eau=[PointEau("douche", (4, 4)), PointEau("lavabo", (5, 4))],
    )
    exporter_dxf_piece(piece, str(tmp_path / "p.dxf"))
    doc = _lire(tmp_path / "p.dxf")
    assert doc.units == ezdxf.units.M
    assert len([e for e in _calque(doc, "ELEC") if e.dxftype() == "INSERT"]) == len(TYPES_ELEC)
    assert all(e.dxf.name in doc.blocks for e in doc.modelspace().query("INSERT"))
    assert len(_calque(doc, "EAU")) == 2 and len(_calque(doc, "VOLUMES_EAU")) == 2
    assert len(_calque(doc, "CIRCUITS")) == len(TYPES_ELEC) - 1
    assert sorted(e.dxftype() for e in _calque(doc, "OUVERTURES")) == ["ARC", "LINE", "LINE", "LINE", "LINE"]


@pytest.mark.parametrize("mur", MURS)
def test_arc_de_porte_relie_le_battant_au_mur(tmp_path, mur):
    piece = Piece("P", 4, 3, ouvertures=[Ouverture("porte_interieure", mur, 1, 0.8)])
    exporter_dxf_piece(piece, str(tmp_path / "p.dxf"))
    doc = _lire(tmp_path / "p.dxf")
    (arc,) = doc.modelspace().query("ARC")
    assert (arc.dxf.end_angle - arc.dxf.start_angle) % 360 == pytest.approx(90)
    milieu = arc.dxf.start_angle + 45
    x, y, _ = arc.dxf.center + ezdxf.math.Vec3.from_deg_angle(milieu, 0.8)
    assert 0 < x < 4 and 0 < y < 3  # s'ouvre dans la pièce


def test_logement_niveaux_cote_a_cote(tmp_path):
    projet = ProjetLogement("M", [
        Piece("Entrée", 4, 3, origine=(2, 1), electricite=[
            PointElectrique("tableau_elec", (0, 1)), PointElectrique("prise_simple", (1, 1), circuit_id="C1")]),
        Piece("Salon", 5, 3, origine=(6.2, 1), electricite=[PointElectrique("prise_simple", (1, 1), circuit_id="C1")]),
        Piece("Chambre", 4, 3, origine=(2, 1), niveau=1, electricite=[
            PointElectrique("prise_simple", (1, 1), circuit_id="C1")]),
        Piece("Pas placée", 2, 2),
    ], hauteur_etage=6)  # monter coûte plus que passer au salon
    exporter_dxf_logement(projet, str(tmp_path / "l.dxf"))
    doc = _lire(tmp_path / "l.dxf")
    textes = {t.dxf.text: t.dxf.insert for t in doc.modelspace().query("TEXT")}
    assert {"Entrée", "Salon", "Chambre", "Rez-de-chaussée", "1er étage"} <= set(textes)
    assert "Pas placée" not in textes
    assert textes["Chambre"].x > textes["Salon"].x + 5
    assert len(_calque(doc, "CIRCUITS")) == 2  # tableau, Entrée, Salon ; pas de trait vers l'étage
