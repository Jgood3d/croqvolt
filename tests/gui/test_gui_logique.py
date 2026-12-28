"""Interface testée avec de vrais widgets PyQt6, sans affichage (voir conftest.py)."""

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from plan_elec.domaine import TYPES_ELEC, charger_json, verifier_coherence  # noqa: E402
from plan_elec.gui import actions  # noqa: E402


def _noms(f):
    return [p.nom for p in f.projet.pieces]


def _liste(f):
    return [f.list_pieces.item(i).text() for i in range(f.list_pieces.count())]


# --- onglets ----------------------------------------------------------
def test_saisie_electrique_valide_puis_refusee(f, messages):
    elec = f.onglets[2]
    elec.t_x.setText("2,5")
    elec.t_y.setText("1")
    elec.ajouter()
    point = f.piece_active.electricite[0]
    assert (point.type, point.position, point.hauteur) == ("prise_simple", (2.5, 1.0), 0.3)
    for champ, valeur, attendu in (
        (elec.t_x, "99", "en dehors"), (elec.t_haut, "9", "Hauteur"), (elec.t_haut, "abc", "pas un nombre"),
    ):
        avant = champ.text()
        champ.setText(valeur)
        elec.ajouter()
        assert attendu in messages[-1]
        champ.setText(avant)
    assert len(f.piece_active.electricite) == 1


def test_tous_les_types_electriques_ajout_et_edition(f):
    elec = f.onglets[2]
    for i, type_ in enumerate(TYPES_ELEC):
        elec.c_type.setCurrentIndex(i)
        elec.ajouter()
    assert [e.type for e in f.piece_active.electricite] == list(TYPES_ELEC)
    assert "Erreur" not in f.panneau_plan.lbl_statut.text()
    elec.liste.setCurrentRow(3)
    elec.clic_liste(elec.liste.item(3))
    assert elec.t_label.text() == "Va-et-vient"
    elec.t_haut.setText("1.2")
    elec.modifier()
    assert (f.piece_active.electricite[3].type, f.piece_active.electricite[3].hauteur) == ("va_et_vient", 1.2)


def test_dimensions_ouvertures_et_eau(f, messages):
    dim, ouv, _, eau = f.onglets
    dim.txt_largeur.setText("-3")
    assert dim.appliquer() is False and dim.txt_largeur.text() == "5.0"
    dim.txt_largeur.setText("6,5")
    assert dim.appliquer() is True and f.piece_active.largeur == 6.5
    ouv.t_pos.setText("5")
    ouv.t_larg.setText("3")
    ouv.ajouter()
    assert not f.piece_active.ouvertures and "dépasse" in messages[-1]
    ouv.t_larg.setText("1")
    ouv.ajouter()
    assert f.piece_active.ouvertures[0].type == "fenetre_1vantail"
    eau.ajouter()
    assert f.piece_active.eau[0].type == "douche"
    dim.txt_largeur.setText("1")
    dim.appliquer()
    assert verifier_coherence(f.piece_active)


# --- pièces et historique ---------------------------------------------
def test_fleches_du_clavier_changent_la_piece_editee(f):
    f.ajouter_nouvelle_piece()
    f.list_pieces.setFocus()
    QTest.keyClick(f.list_pieces, Qt.Key.Key_Up)
    assert f.list_pieces.currentItem().text() == f.piece_active.nom == "Salon"
    assert f.onglets[0].txt_nom.text() == "Salon"


def test_clic_change_la_piece_editee(f):
    f.ajouter_nouvelle_piece()
    rect = f.list_pieces.visualItemRect(f.list_pieces.item(0))
    QTest.mouseClick(f.list_pieces.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
    assert f.piece_active is f.projet.pieces[0]


def test_dupliquer_deplacer_supprimer_et_annuler(f):
    assert not f.btn_supprimer.isEnabled()
    f.btn_dupliquer.click()
    assert _noms(f) == _liste(f) == ["Salon", "Salon (copie)"]
    f.btn_monter.click()
    assert _noms(f) == _liste(f) == ["Salon (copie)", "Salon"]
    assert f.piece_active.nom == "Salon (copie)" and not f.btn_monter.isEnabled()
    f.btn_supprimer.click()
    assert _noms(f) == _liste(f) == ["Salon"] and f.piece_active.nom == "Salon"
    f.annuler()
    assert _noms(f) == ["Salon (copie)", "Salon"] and f.piece_active.nom == "Salon (copie)"
    f.annuler()
    f.annuler()
    assert _noms(f) == ["Salon"] and not f.est_modifie
    f.retablir()
    assert len(f.projet.pieces) == 2


# --- fichier ----------------------------------------------------------
def test_enregistrer_puis_rouvrir(f, tmp_path, monkeypatch):
    chemin = str(tmp_path / "maison.json")
    monkeypatch.setattr(actions, "choisir_sortie", lambda *a: chemin)
    f.txt_projet.setText("Maison")
    f.onglets[0].txt_largeur.setText("7")  # champ encore en cours de frappe
    assert actions.enregistrer_projet(f)
    assert not f.est_modifie and not f.isWindowModified()
    projet = charger_json(chemin)
    assert projet.nom == "Maison" and projet.pieces[0].largeur == 7

    # ensuite, Enregistrer ne redemande pas le fichier
    monkeypatch.setattr(actions, "choisir_sortie", lambda *a: pytest.fail("question inutile"))
    f.ajouter_nouvelle_piece()
    assert f.isWindowModified() and actions.enregistrer_projet(f)

    actions.nouveau_projet(f)
    assert _noms(f) == ["Salon"] and f.chemin_projet is None and not f.historique.peut_annuler
    monkeypatch.setattr(actions, "choisir_projet", lambda *a: chemin)
    actions.ouvrir_projet(f)
    assert len(f.projet.pieces) == 2 and f.txt_projet.text() == "Maison" and f.chemin_projet == chemin


@pytest.mark.parametrize("choix, fermee", [("annuler", False), ("abandonner", True), ("enregistrer", True)])
def test_fermeture_avec_modifications(f, tmp_path, monkeypatch, choix, fermee):
    chemin = tmp_path / "p.json"
    monkeypatch.setattr(actions, "demander_enregistrement", lambda *a: choix)
    monkeypatch.setattr(actions, "choisir_sortie", lambda *a: str(chemin))
    f.ajouter_nouvelle_piece()
    assert f.close() is fermee
    assert chemin.exists() is (choix == "enregistrer")


def test_fermeture_sans_modification_ne_demande_rien(f, monkeypatch):
    monkeypatch.setattr(actions, "demander_enregistrement", lambda *a: pytest.fail("question inutile"))
    assert f.close()


def test_renoncer_au_choix_du_fichier_garde_la_fenetre_ouverte(f, monkeypatch):
    monkeypatch.setattr(actions, "demander_enregistrement", lambda *a: "enregistrer")
    monkeypatch.setattr(actions, "choisir_sortie", lambda *a: "")
    f.ajouter_nouvelle_piece()
    assert not f.close()


def test_exports(f, tmp_path, monkeypatch, messages):
    pytest.importorskip("ezdxf")
    ouverts = []
    monkeypatch.setattr(actions, "ouvrir_avec_le_systeme", ouverts.append)
    monkeypatch.setattr(actions, "choisir_sortie", lambda fen, titre, nom, ext, filtre: str(tmp_path / f"s.{ext}"))
    actions.generer_pdf(f)
    actions.exporter_dxf(f)
    assert (tmp_path / "s.pdf").exists() and (tmp_path / "s.dxf").exists()
    assert ouverts == [str(tmp_path / "s.pdf")] and not messages


def test_nom_de_fichier_sans_caractere_interdit():
    assert actions.nom_de_fichier('Maison A/B : "2" ?') == "Maison A-B - -2- -"
    assert actions.nom_de_fichier(" . ") == "Sans nom"
