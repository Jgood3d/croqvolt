from plan_elec.domaine import (
    Piece, PointEau, ProjetLogement, deplacer_piece, dupliquer_piece, nouvelle_piece,
)


def _projet():
    return ProjetLogement("M", [Piece(n, 3, 3) for n in "ABC"])


def _noms(projet):
    return [p.nom for p in projet.pieces]


def test_dupliquer_copie_independante_au_nom_unique():
    projet = _projet()
    assert dupliquer_piece(projet, 0) == 1
    dupliquer_piece(projet, 0)
    assert _noms(projet) == ["A", "A (copie) 2", "A (copie)", "B", "C"]
    projet.pieces[1].eau.append(PointEau("douche", (1, 1)))
    assert projet.pieces[0].eau == []


def test_deplacer_borne_aux_extremites():
    projet = _projet()
    assert deplacer_piece(projet, 0, 1) == 1 and _noms(projet) == ["B", "A", "C"]
    assert deplacer_piece(projet, 0, -1) == 0 and _noms(projet) == ["B", "A", "C"]


def test_nouvelle_piece_ne_reprend_pas_un_nom_existant():
    projet = ProjetLogement("M", [Piece("Salon", 3, 3), Piece("Pièce 3", 3, 3)])
    assert nouvelle_piece(projet).nom == "Pièce 4"
