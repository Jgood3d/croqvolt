import pytest

from plan_elec.domaine import (
    ErreurSaisie, Ouverture, Piece, PointElectrique, ProjetLogement, ReglageCircuit, accrocher_piece,
    bilan_circuits, chaines_circuits, charger_json, chevauchements, dupliquer_piece, positions_affichage,
    sauvegarder_json, traits_murs,
)


def pt(type_, x, y, circuit="C1", h=2.5):
    return PointElectrique(type_, (x, y), circuit_id=circuit, hauteur=h)


A = Piece("A", 5, 4)
B = Piece("B", 3, 3)


@pytest.mark.parametrize("vise, attendu", [
    ((5.3, 0.1), (5.2, 0)),       # à droite de A, un mur entre les deux, bas alignés
    ((-3.1, 1.2), (-3.2, 1.0)),   # à gauche, hauts alignés
    ((0.2, 4.3), (0, 4.2)),       # au-dessus
    ((5.3, 0.52), (5.2, 0.5)),    # collé, sans bord proche : arrondi à 5 cm
    ((20.02, 9.01), (20, 9)),     # loin de tout
])
def test_accroche_a_la_voisine(vise, attendu):
    assert accrocher_piece(B, *vise, [(A, (0, 0))]) == attendu


def test_placement_libre():
    assert accrocher_piece(B, 5.293, 0.107, [(A, (0, 0))], libre=True) == (5.29, 0.11)


def test_chevauchement_au_meme_niveau_seulement():
    p = ProjetLogement("M", [Piece("A", 5, 4, origine=(0, 0)), Piece("B", 3, 3, origine=(5.2, 0))])
    assert chevauchements(p) == []
    p.pieces[1].origine = (4, 0)
    assert chevauchements(p) == [(p.pieces[0], p.pieces[1])]
    p.pieces[1].niveau = 1
    assert chevauchements(p) == []


def test_pieces_en_attente_affichees_a_droite_sans_chevaucher():
    p = ProjetLogement("M", [Piece("A", 5, 4, origine=(0, 0)), Piece("B", 3, 3), Piece("C", 2, 2), Piece("D", 2, 2, niveau=1)])
    assert [(q.nom, o) for q, o in positions_affichage(p, 0)] == [("A", (0, 0)), ("B", (7, 0)), ("C", (11, 0))]


# --- murs ---

def _couvre(traits, x, y):
    """Un trait de mur passe-t-il par ce point ?"""
    return any(
        min(a[0], b[0]) - 1e-6 <= x <= max(a[0], b[0]) + 1e-6
        and min(a[1], b[1]) - 1e-6 <= y <= max(a[1], b[1]) + 1e-6
        for a, b in traits
    )


def test_porte_perce_les_deux_murs_de_pieces_voisines():
    a = Piece("A", 5, 4, ouvertures=[Ouverture("porte_interieure", "est", 1, 0.9)])
    traits = traits_murs([(a, (0, 0)), (Piece("B", 3, 4), (5.2, 0))])
    for x in (5.0, 5.2):
        assert not _couvre(traits, x, 1.5)  # dans la porte
        assert _couvre(traits, x, 0.5) and _couvre(traits, x, 2.5)
    assert _couvre(traits, 5.1, 1.0) and _couvre(traits, 5.1, 1.9)  # tableaux
    assert _couvre(traits, 0, 1.5) and _couvre(traits, -0.2, 1.5)


def test_mur_exterieur_ne_traverse_pas_la_piece_voisine():
    traits = traits_murs([(Piece("A", 5, 4), (0, 0)), (Piece("B", 3, 4), (5.1, 0))])
    assert not _couvre(traits, 5.2, 2) and _couvre(traits, 5.1, 2)


# --- longueurs entre pièces (points au plafond : trajets horizontaux seulement) ---

def _maison(**kw):
    return ProjetLogement("M", [
        Piece("Loin", 3, 4, origine=(8.4, 0), electricite=[pt("point_lumineux", 1, 1), pt("point_lumineux", 2, 1)]),
        Piece("Entrée", 5, 4, origine=(0, 0), electricite=[pt("tableau_elec", 0, 1, "")]),
        Piece("Milieu", 3, 4, origine=(5.2, 0), electricite=[pt("point_lumineux", 1, 1)]),
    ], marge_cable=0, **kw)


def test_liaison_de_proche_en_proche_depuis_le_tableau():
    p = _maison()
    (b,) = bilan_circuits(p)
    # tableau (0 ; 1) -> Milieu (6,2 ; 1) -> Loin (9,4 ; 1), puis 1 m dans la pièce
    assert b.liaison == pytest.approx(6.2 + 3.2) and b.longueur_pieces == 1
    assert b.longueur_totale == pytest.approx(10.4)
    (chaine,) = chaines_circuits(p)["C1"]
    assert [q.nom for q, _ in chaine] == ["Entrée", "Milieu", "Loin", "Loin"]


def test_liaison_change_de_niveau():
    p = _maison(hauteur_etage=3)
    p.pieces[0].niveau = 1
    assert bilan_circuits(p)[0].liaison == pytest.approx(9.4 + 3)


@pytest.mark.parametrize("i", [0, 1, 2])
def test_liaison_inconnue_si_une_piece_n_est_pas_placee(i):
    p = _maison()
    p.pieces[i].origine = None
    assert bilan_circuits(p)[0].liaison is None
    assert len(chaines_circuits(p)["C1"]) == 2  # une chaîne par pièce
    p.circuits["C1"] = ReglageCircuit(liaison=12)
    assert bilan_circuits(p)[0].liaison == 12


def test_tableau_au_nom_du_circuit_dans_une_autre_piece():
    p = _maison()
    p.pieces[1].electricite[0].circuit_id = "C1"
    (b,) = bilan_circuits(p)
    assert b.pieces == ["Loin", "Milieu"] and b.liaison == pytest.approx(9.4)


def test_circuit_dans_la_piece_du_tableau_et_ailleurs():
    p = _maison()
    p.pieces[1].electricite.append(pt("point_lumineux", 2, 1))
    assert bilan_circuits(p)[0].liaison == pytest.approx(2 + 4.2 + 3.2)


# --- fichier ---

def test_positions_enregistrees(tmp_path):
    f = tmp_path / "p.json"
    p = _maison(hauteur_etage=3.1)
    p.pieces[0].niveau = -1
    p.pieces[2].origine = None
    sauvegarder_json(p, str(f))
    assert charger_json(str(f)) == p


@pytest.mark.parametrize("champ", ['"niveau": 12', '"origine": [1]', '"origine": ["a", 2]'])
def test_position_invalide_refusee(tmp_path, champ):
    f = tmp_path / "p.json"
    f.write_text('{"pieces": [{"nom": "A", "largeur": 3, "longueur": 3, %s}]}' % champ, encoding="utf-8")
    with pytest.raises(ErreurSaisie):
        charger_json(str(f))


def test_copie_d_une_piece_a_placer():
    p = _maison()
    dupliquer_piece(p, 0)
    assert p.pieces[0].origine and p.pieces[1].origine is None
