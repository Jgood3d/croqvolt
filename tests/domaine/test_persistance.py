import pytest

from plan_elec.domaine import (
    ErreurSaisie, Ouverture, Piece, PointEau, PointElectrique, ProjetLogement,
    charger_json, sauvegarder_json,
)


def pt(type_, pos, **kw):
    return PointElectrique(type=type_, position=pos, **kw)


# --- JSON ---

def test_aller_retour_json(tmp_path):
    projet = ProjetLogement("Maison", [Piece(
        "Cuisine", 4.0, 3.5,
        ouvertures=[Ouverture("fenetre_1vantail", "nord", 1.5, 1.2)],
        electricite=[
            pt("arrivee_alim", (1, 1), label="Arrivée", circuit_id="C1",
               est_arrivee=True, provenance="GTL", hauteur=1.1),
            pt("prise_double", (2, 1), circuit_id="C1"),
        ],
        eau=[PointEau("lavabo", (0.5, 3.2), label="Évier")],
    )])
    f = tmp_path / "p.json"
    sauvegarder_json(projet, str(f))
    assert charger_json(str(f)) == projet


def test_json_hauteur_plafond_et_ancien_format(tmp_path):
    projet = ProjetLogement("M", [Piece("A", 4, 3, hauteur_plafond=2.7)])
    f = tmp_path / "p.json"
    sauvegarder_json(projet, str(f))
    assert charger_json(str(f)).pieces[0].hauteur_plafond == 2.7
    f.write_text('{"pieces": [{"nom": "A", "largeur": 3, "longueur": 3}]}', encoding="utf-8")
    assert charger_json(str(f)).pieces[0].hauteur_plafond == 2.5


@pytest.mark.parametrize("contenu", [
    "pas du json",
    '{"pieces": [{"nom": "A"}]}',
    '{"pieces": [{"nom": "A", "largeur": -2, "longueur": 3}]}',
    '{"pieces": [{"nom": "A", "largeur": 3, "longueur": 3, "electricite": [{"position": [1, 1]}]}]}',
    "[1, 2]",
    '{"pieces": [{"nom": "A", "largeur": 3, "longueur": 3, "electricite": [{"type": "prise_simple", "position": ["a", 1]}]}]}',
    '{"pieces": [{"nom": "A", "largeur": 3, "longueur": 3, "electricite": [{"type": "inconnu", "position": [1, 1]}]}]}',
])
def test_chargement_json_invalide_leve_erreur_saisie(tmp_path, contenu):
    f = tmp_path / "bad.json"
    f.write_text(contenu, encoding="utf-8")
    with pytest.raises(ErreurSaisie):
        charger_json(str(f))


def test_chargement_json_ancien_format_sans_provenance(tmp_path):
    f = tmp_path / "old.json"
    f.write_text(
        '{"nom": "X", "pieces": [{"nom": "A", "largeur": 3, "longueur": 3,'
        ' "electricite": [{"type": "prise_simple", "position": [1, 1]}]}]}',
        encoding="utf-8",
    )
    projet = charger_json(str(f))
    assert projet.pieces[0].electricite[0].provenance == ""
    assert projet.pieces[0].electricite[0].position == (1, 1)
