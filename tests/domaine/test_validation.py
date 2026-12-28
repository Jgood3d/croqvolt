import math

import pytest

from plan_elec.domaine import (
    ErreurSaisie, Ouverture, Piece, PointEau, PointElectrique, lire_nombre,
    valider_dimensions, valider_hauteur, valider_ouverture, valider_position,
    verifier_coherence,
)


@pytest.mark.parametrize("texte,attendu", [("4.5", 4.5), ("4,5", 4.5), (" 3 ", 3.0), ("-1", -1.0)])
def test_lire_nombre_ok(texte, attendu):
    assert lire_nombre(texte) == attendu


@pytest.mark.parametrize("texte", ["", "  ", "abc", "1.2.3", "nan", "inf", "-inf"])
def test_lire_nombre_refuse(texte):
    with pytest.raises(ErreurSaisie):
        lire_nombre(texte, "X")


def test_message_contient_le_nom_du_champ():
    with pytest.raises(ErreurSaisie, match="Largeur"):
        lire_nombre("abc", "Largeur")


@pytest.mark.parametrize("l,L,h", [(0, 3, 2.5), (-1, 3, 2.5), (3, 0.1, 2.5),
                                   (51, 3, 2.5), (3, 3, 1.0), (3, 3, 7.0)])
def test_dimensions_invalides(l, L, h):
    with pytest.raises(ErreurSaisie):
        valider_dimensions(l, L, h)


def test_dimensions_valides_aux_bornes():
    valider_dimensions(0.5, 50, 1.8)
    valider_dimensions(3, 4, 2.5)


def test_position_dans_et_hors_piece():
    valider_position(0, 0, 4, 3)
    valider_position(4, 3, 4, 3)  # coins inclus
    for x, y in [(-0.1, 1), (1, 3.01), (4.01, 1)]:
        with pytest.raises(ErreurSaisie):
            valider_position(x, y, 4, 3)


def test_hauteur_de_pose():
    valider_hauteur(0, 2.5)
    valider_hauteur(2.5, 2.5)
    for h in (-0.1, 2.6):
        with pytest.raises(ErreurSaisie):
            valider_hauteur(h, 2.5)


def test_ouverture_longueur_du_mur_selon_orientation():
    valider_ouverture("nord", 1, 3, largeur=4, longueur=2)  # mur de 4 m
    with pytest.raises(ErreurSaisie):
        valider_ouverture("est", 1, 3, largeur=4, longueur=2)  # mur de 2 m


@pytest.mark.parametrize("mur,pos,larg", [("nord", -1, 1), ("nord", 1, 0), ("nord", 3.5, 1), ("plafond", 0, 1)])
def test_ouverture_invalide(mur, pos, larg):
    with pytest.raises(ErreurSaisie):
        valider_ouverture(mur, pos, larg, 4, 3)


def test_verifier_coherence_detecte_les_elements_hors_pieces():
    p = Piece("A", 2, 2,
              ouvertures=[Ouverture("porte_interieure", "nord", 1.5, 1.0)],
              electricite=[PointElectrique("prise_simple", (5, 1), hauteur=0.3),
                           PointElectrique("point_lumineux", (1, 1), hauteur=3.0)],
              eau=[PointEau("lavabo", (1, 9))])
    assert len(verifier_coherence(p)) == 4


def test_verifier_coherence_piece_saine():
    p = Piece("A", 4, 3, ouvertures=[Ouverture("porte_interieure", "sud", 1, 0.9)],
              electricite=[PointElectrique("prise_simple", (1, 1))],
              eau=[PointEau("lavabo", (2, 2))])
    assert verifier_coherence(p) == []
