import json

import pytest

from plan_elec.domaine import (
    CALIBRES, SECTIONS, USAGES_CIRCUIT, ErreurSaisie, Piece, PointElectrique, ProjetLogement,
    ReglageCircuit, bilan_circuits, cable_par_section, charger_json, remarques, sauvegarder_json,
)
from plan_elec.domaine.catalogue import CALIBRE_MAX_SECTION


def pt(type_, x=1.0, y=1.0, circuit="C1", **kw):
    return PointElectrique(type_, (x, y), circuit_id=circuit, **kw)


def projet(*points, **kw):
    return ProjetLogement("M", [Piece("Salon", 5, 4, electricite=list(points))], **kw)


def bilan(p):
    (b,) = bilan_circuits(p)
    return b


def test_catalogue_des_usages_coherent():
    for u in USAGES_CIRCUIT.values():
        assert u.section in SECTIONS and u.calibre in CALIBRES
        assert u.calibre <= u.calibre_max <= CALIBRE_MAX_SECTION[u.section]


@pytest.mark.parametrize("types, usage", [
    (["prise_simple", "arrivee_alim"], "prises_20"),
    (["point_lumineux", "interrupteur_simple", "va_et_vient"], "eclairage"),
    (["sortie_cable"], "appareil"),
])
def test_usage_deduit_des_points(types, usage):
    b = bilan(projet(*(pt(t) for t in types)))
    assert b.usage is USAGES_CIRCUIT[usage] and b.alertes == []


@pytest.mark.parametrize("usage, maxi", [
    ("eclairage", 8), ("prises_16", 8), ("prises_20", 12), ("prises_cuisine", 6), ("appareil", 1),
])
def test_nombre_de_points_limite(usage, maxi):
    type_ = "point_lumineux" if usage == "eclairage" else "prise_simple"
    reglages = {"C1": ReglageCircuit(usage)}
    assert bilan(projet(*[pt(type_)] * maxi, circuits=reglages)).alertes == []
    (alerte,) = bilan(projet(*[pt(type_)] * (maxi + 1), circuits=reglages)).alertes
    assert f"{maxi + 1} points pour {maxi}" in alerte


def test_prise_double_compte_deux_et_commandes_zero():
    b = bilan(projet(pt("prise_double"), pt("prise_simple"), pt("interrupteur_simple"), pt("arrivee_alim")))
    assert b.nb_points == 3


def test_circuit_partage_entre_pieces():
    p = ProjetLogement("M", [
        Piece("A", 5, 4, electricite=[pt("prise_double")] * 4),
        Piece("B", 5, 4, electricite=[pt("prise_double")] * 3),
    ])
    b = bilan(p)
    assert b.pieces == ["A", "B"] and b.nb_points == 14 and "14 points pour 12" in b.alertes[0]


@pytest.mark.parametrize("section, calibre, extraits", [
    (2.5, 20, []),
    (4.0, 20, []),
    (2.5, 32, ["32 A : 20 A au maximum"]),
    (1.5, 16, ["1,5 mm² : 2,5 mm² au minimum"]),
    (1.5, 20, ["2,5 mm² au minimum", "20 A : 16 A au maximum"]),
])
def test_section_et_calibre(section, calibre, extraits):
    b = bilan(projet(pt("prise_simple"), circuits={"C1": ReglageCircuit("prises_20", calibre, section)}))
    assert len(b.alertes) == len(extraits)
    assert all(e in a for e, a in zip(extraits, b.alertes))


def test_prises_et_eclairage_ensemble_a_verifier():
    assert "à vérifier" in bilan(projet(pt("prise_simple"), pt("point_lumineux"))).alertes[0]


# --- longueurs (plafond à 2,5 m) ---

def test_liaison_calculee_si_le_tableau_est_dans_la_piece():
    b = bilan(projet(
        pt("tableau_elec", 0, 0, circuit="", hauteur=1.5),
        pt("prise_simple", 3, 1, hauteur=0.3), pt("prise_simple", 4, 1, hauteur=0.3),
    ))
    assert b.liaison == pytest.approx(3 + 1 + 1.0 + 2.2)
    assert b.longueur_pieces == pytest.approx(1 + 2.2 + 2.2)
    assert b.longueur_totale == pytest.approx((7.2 + 5.4) * 1.1)


def test_tableau_portant_le_nom_du_circuit_n_est_pas_compte_deux_fois():
    b = bilan(projet(pt("prise_simple", 3, 1, hauteur=0.3), pt("tableau_elec", 0, 0, hauteur=1.5)))
    assert (b.liaison, b.longueur_pieces) == (0.0, pytest.approx(7.2))
    assert bilan_circuits(projet(pt("tableau_elec"))) == []


def test_liaison_a_saisir_et_marge():
    p = projet(pt("prise_simple"))
    assert bilan(p).liaison is None and "C1" in remarques(p, bilan_circuits(p))[0]
    p.circuits["C1"] = ReglageCircuit(liaison=10)
    p.marge_cable = 20
    assert bilan(p).longueur_totale == 12 and remarques(p, bilan_circuits(p)) == []


def test_cable_par_section_et_points_sans_circuit():
    p = projet(
        pt("prise_simple", circuit="P"), pt("point_lumineux", circuit="L"), pt("point_lumineux", circuit="L2"),
        pt("prise_simple", circuit=""), marge_cable=0,
        circuits={"P": ReglageCircuit(liaison=5), "L": ReglageCircuit(liaison=3), "L2": ReglageCircuit(liaison=4)},
    )
    bilans = bilan_circuits(p)
    assert cable_par_section(bilans) == {1.5: 7, 2.5: 5}
    assert remarques(p, bilans) == ["1 point(s) sans circuit, non compté(s) : Salon"]


# --- fichier ---

def test_reglages_enregistres_et_anciens_fichiers_lisibles(tmp_path):
    f = tmp_path / "p.json"
    p = projet(pt("prise_simple"), circuits={"C1": ReglageCircuit("prises_16", 10, 2.5, 7.5)}, marge_cable=15)
    sauvegarder_json(p, str(f))
    assert charger_json(str(f)) == p
    f.write_text('{"nom": "X", "pieces": []}', encoding="utf-8")
    ancien = charger_json(str(f))
    assert ancien.circuits == {} and ancien.marge_cable == 10


@pytest.mark.parametrize("reglage", [
    {"usage": "inconnu"}, {"calibre": 63}, {"section": 0}, {"liaison": -1}, {"liaison": "x"}, "texte",
])
def test_reglage_invalide_refuse(tmp_path, reglage):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"pieces": [], "circuits": {"C1": reglage}}), encoding="utf-8")
    with pytest.raises(ErreurSaisie):
        charger_json(str(f))
