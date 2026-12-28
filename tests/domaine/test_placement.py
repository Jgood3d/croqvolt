import pytest

from plan_elec.domaine import (
    Piece, placer_ouverture, placer_point, segment_ouverture, valider_ouverture,
)

PIECE = Piece("P", 5.0, 3.73)


@pytest.mark.parametrize("vise, attendu", [
    ((2.52, 0.25), (2.5, 0.1)),    # mur sud
    ((2.52, 3.60), (2.5, 3.63)),   # mur nord
    ((0.05, 1.98), (0.1, 2.0)),    # mur ouest
    ((9.0, 2.0), (4.9, 2.0)),      # hors de la pièce : ramené sur le mur est
    ((2.52, 1.98), (2.5, 2.0)),    # loin des murs : arrondi à 5 cm
    ((0.22, 0.02), (0.2, 0.1)),    # près d'un angle : un seul mur accroche
])
def test_accroche_au_mur_le_plus_proche(vise, attendu):
    assert placer_point(PIECE, *vise) == attendu


def test_placement_libre_et_sans_accroche():
    assert placer_point(PIECE, 2.523, 0.247, libre=True) == (2.52, 0.25)
    assert placer_point(PIECE, 2.52, 0.24, accroche_murs=False) == (2.5, 0.25)


def test_ouverture_centree_sur_le_mur_le_plus_proche():
    assert placer_ouverture(PIECE, 2.5, 3.5, 1.0) == ("nord", 2.0)
    assert placer_ouverture(PIECE, 0.1, 1.5, 0.9) == ("ouest", 1.05)


@pytest.mark.parametrize("x", [-3, 0, 4.9, 12])
@pytest.mark.parametrize("y", [-1, 0, 2, 3.7, 9])
@pytest.mark.parametrize("largeur", [0.73, 3.73, 4.0, 5.0])
def test_ouverture_toujours_valide(x, y, largeur):
    mur, pos = placer_ouverture(PIECE, x, y, largeur)
    valider_ouverture(mur, pos, largeur, PIECE.largeur, PIECE.longueur)


def test_ouverture_trop_large_pour_tous_les_murs():
    assert placer_ouverture(PIECE, 1, 1, 5.5) is None


def test_segment_ouverture():
    assert segment_ouverture(PIECE, "est", 1, 0.9) == ((5.0, 1), (5.0, 1.9))
