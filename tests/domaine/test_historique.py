from plan_elec.domaine import Historique, Piece, ProjetLogement


def etat(projet, idx=0):
    return (projet, idx)


def test_annuler_restaure_l_etat_precedent():
    h, projet = Historique(), ProjetLogement("P", [Piece("A", 3, 3)])
    h.enregistrer(etat(projet))
    projet.pieces[0].largeur = 9
    restaure = h.annuler(etat(projet))
    assert restaure[0].pieces[0].largeur == 3
    assert restaure[0] is not projet  # copie profonde


def test_retablir_apres_annuler():
    h, projet = Historique(), ProjetLogement("P", [Piece("A", 3, 3)])
    h.enregistrer(etat(projet))
    projet.pieces[0].largeur = 9
    avant = h.annuler(etat(projet))
    apres = h.retablir(etat(avant[0]))
    assert apres[0].pieces[0].largeur == 9


def test_nouvelle_action_efface_le_retablissement():
    h, projet = Historique(), ProjetLogement("P", [Piece("A", 3, 3)])
    h.enregistrer(etat(projet))
    h.annuler(etat(projet))
    assert h.peut_retablir
    h.enregistrer(etat(projet))
    assert not h.peut_retablir


def test_historique_vide():
    h = Historique()
    assert h.annuler(("x", 0)) is None and h.retablir(("x", 0)) is None
    assert not h.peut_annuler and not h.peut_retablir


def test_limite():
    h = Historique(limite=3)
    for i in range(10):
        h.enregistrer(i)
    restes = []
    while (e := h.annuler(None)) is not None:
        restes.append(e)
    assert restes == [9, 8, 7]


def test_vider():
    h = Historique()
    h.enregistrer(1)
    h.vider()
    assert not h.peut_annuler
