import pytest

from plan_elec.domaine import (
    Piece, PointElectrique, calculer_nomenclature, circuits_ordonnes,
    estimer_longueur_cables,
)


def pt(type_, pos, **kw):
    return PointElectrique(type=type_, position=pos, **kw)


# --- Nomenclature ---

def test_nomenclature():
    p = Piece("Salon", 5, 4, electricite=[
        pt("prise_simple", (1, 1)), pt("prise_simple", (2, 1)),
        pt("point_lumineux", (2, 2)),
    ])
    assert calculer_nomenclature(p) == {"prise_simple": 2, "point_lumineux": 1}



# --- Estimation de câble (cheminement au plafond, H = 2.5 m par défaut) ---

def test_cable_sans_circuit():
    p = Piece("Salon", 5, 4, electricite=[pt("prise_simple", (1, 1))])
    assert estimer_longueur_cables(p) == 0.0


def test_cable_un_segment_utilise_les_hauteurs():
    p = Piece("Salon", 5, 4, electricite=[
        pt("prise_simple", (0, 0), circuit_id="C1", hauteur=0.3),
        pt("interrupteur_simple", (2, 1), circuit_id="C1", hauteur=1.1),
    ])
    # horizontal 3 + montée (2.5-0.3) + descente (2.5-1.1)
    assert estimer_longueur_cables(p) == pytest.approx(3 + 2.2 + 1.4)


def test_cable_depend_de_la_hauteur_sous_plafond():
    pts = [pt("prise_simple", (0, 0), circuit_id="C1"),
           pt("prise_simple", (1, 0), circuit_id="C1")]
    bas = Piece("A", 5, 4, electricite=list(pts), hauteur_plafond=2.5)
    haut = Piece("A", 5, 4, electricite=list(pts), hauteur_plafond=3.0)
    assert estimer_longueur_cables(haut) == pytest.approx(
        estimer_longueur_cables(bas) + 2 * 0.5)


def test_cable_independant_de_l_ordre_de_saisie():
    a = pt("arrivee_alim", (0, 0), circuit_id="C1", est_arrivee=True, hauteur=2.5)
    b = pt("prise_simple", (1, 0), circuit_id="C1")
    c = pt("prise_simple", (5, 0), circuit_id="C1")
    d = pt("prise_simple", (3, 0), circuit_id="C1")
    p1 = Piece("S", 6, 4, electricite=[a, c, d, b])
    p2 = Piece("S", 6, 4, electricite=[a, b, d, c])
    assert estimer_longueur_cables(p1) == estimer_longueur_cables(p2)


def test_ordre_de_cablage_part_de_l_arrivee_puis_plus_proche_voisin():
    a = pt("arrivee_alim", (0, 0), circuit_id="C1", est_arrivee=True)
    loin = pt("prise_simple", (5, 0), circuit_id="C1")
    moyen = pt("prise_simple", (3, 0), circuit_id="C1")
    proche = pt("prise_simple", (1, 0), circuit_id="C1")
    p = Piece("S", 6, 4, electricite=[loin, moyen, a, proche])
    assert circuits_ordonnes(p)["C1"] == [a, proche, moyen, loin]


def test_cable_circuits_independants():
    p = Piece("Salon", 5, 4, electricite=[
        pt("point_lumineux", (0, 0), circuit_id="C1", hauteur=2.5),
        pt("point_lumineux", (1, 0), circuit_id="C1", hauteur=2.5),
        pt("point_lumineux", (0, 0), circuit_id="C2", hauteur=2.5),
        pt("point_lumineux", (0, 2), circuit_id="C2", hauteur=2.5),
    ])
    assert estimer_longueur_cables(p) == pytest.approx(1 + 2)


def test_lister_arrivees():
    from plan_elec.domaine import ProjetLogement, lister_arrivees

    a = pt("arrivee_alim", (0, 0), provenance="GTL", est_arrivee=True)
    b = pt("arrivee_alim", (1, 1), provenance="Grenier")  # reconnue par son type
    p1 = Piece("A", 4, 3, electricite=[pt("prise_simple", (1, 1)), a])
    p2 = Piece("B", 4, 3, electricite=[b])
    assert lister_arrivees(ProjetLogement("P", [p1, p2])) == [(p1, a), (p2, b)]
    assert lister_arrivees(ProjetLogement("P", [Piece("C", 3, 3)])) == []
