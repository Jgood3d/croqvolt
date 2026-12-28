import shutil
import subprocess
from io import BytesIO

import pytest

from plan_elec import avertissement
from plan_elec.domaine import (
    Ouverture, Piece, PointEau, PointElectrique, ProjetLogement, circuits_ordonnes,
    verifier_volumes,
)


@pytest.fixture
def piece():
    return Piece(
        "Cuisine", 4.0, 3.5,
        ouvertures=[Ouverture("fenetre_1vantail", "nord", 1.5, 1.2),
                    Ouverture("porte_interieure", "sud", 0.5, 0.9)],
        electricite=[
            PointElectrique("arrivee_alim", (0.1, 0.1), circuit_id="C1",
                            est_arrivee=True, provenance="GTL", hauteur=2.5),
            PointElectrique("prise_simple", (0.5, 3.2), label="Plan de travail", circuit_id="C1"),
            PointElectrique("interrupteur_simple", (3, 0.2), circuit_id="C1", hauteur=1.1),
        ],
        eau=[PointEau("lavabo", (0.5, 3.2), label="Évier")],
    )


def test_dessiner_piece_produit_un_png(piece):
    from plan_elec.rendu import dessiner_piece

    buf = BytesIO()
    dessiner_piece(piece, buf, avec_cotes=True)
    assert buf.getvalue().startswith(b"\x89PNG")


def test_dessiner_sur_axe_retourne_les_anomalies(piece):
    from matplotlib.figure import Figure

    from plan_elec.rendu import dessiner_sur_axe

    piece.eau.append(PointEau("douche", (0.8, 2.8)))
    ax = Figure().add_subplot(111)
    anomalies = dessiner_sur_axe(ax, piece)
    assert anomalies == verifier_volumes(piece) and anomalies


def test_liaisons_tracees_dans_l_ordre_de_cablage(piece):
    from matplotlib.figure import Figure

    from plan_elec.rendu.elements import tracer_liaisons_circuits

    ax = Figure().add_subplot(111)
    tracer_liaisons_circuits(ax, piece)
    ordre = circuits_ordonnes(piece)["C1"]
    attendu = [ordre[0].position, ordre[1].position]
    ligne = ax.lines[0]
    assert list(zip(ligne.get_xdata(), ligne.get_ydata())) == attendu


def test_cotations_ne_plantent_pas(piece):
    from matplotlib.figure import Figure

    from plan_elec.rendu import dessiner_sur_axe

    dessiner_sur_axe(Figure().add_subplot(111), piece, avec_cotes=True)


def _textes(ax):
    return [t.get_text() for t in ax.texts]


def test_axes_x_et_y_titres_et_graduations(piece):
    from matplotlib.figure import Figure

    from plan_elec.rendu import dessiner_sur_axe
    from plan_elec.rendu.plan import graduations

    ax = Figure().add_subplot(111)
    dessiner_sur_axe(ax, piece)
    assert "Axe X" in ax.get_xlabel() and "Axe Y" in ax.get_ylabel()
    assert list(ax.get_xticks()) == graduations(piece.largeur)
    assert list(ax.get_yticks()) == graduations(piece.longueur)
    assert graduations(3) == [0, 0.5, 1, 1.5, 2, 2.5, 3]
    assert graduations(3.5) == [0, 1, 2, 3]
    assert graduations(5) == [0, 1, 2, 3, 4, 5]


def test_hauteur_affichee_pour_prises_et_interrupteurs_seulement():
    from matplotlib.figure import Figure

    from plan_elec.rendu import dessiner_sur_axe

    p = Piece("S", 5, 4, electricite=[
        PointElectrique("prise_simple", (1, 1), label="P", hauteur=0.22),
        PointElectrique("interrupteur_simple", (2, 1), label="I", hauteur=1.1),
        PointElectrique("va_et_vient", (3, 1), label="V", hauteur=1.2),
        PointElectrique("point_lumineux", (2, 2), label="L", hauteur=2.5),
    ])
    ax = Figure().add_subplot(111)
    dessiner_sur_axe(ax, p)
    textes = _textes(ax)
    assert "P\nh = 0.22 m" in textes
    assert "I\nh = 1.1 m" in textes
    assert "V\nh = 1.2 m" in textes  # va-et-vient : symbole d'interrupteur
    assert "L" in textes  # point lumineux : pas de hauteur


def test_etiquettes_au_dessus_des_ouvertures():
    """Les textes ne doivent pas être masqués par la brèche d'une fenêtre ou une porte."""
    from matplotlib.figure import Figure

    from plan_elec.rendu import dessiner_sur_axe

    p = Piece("Chambre", 3, 4,
              ouvertures=[Ouverture("fenetre_1vantail", "nord", 0.5, 1.5),
                          Ouverture("porte_interieure", "sud", 0.2, 0.9)],
              electricite=[PointElectrique("prise_simple", (1, 3.6), label="P", hauteur=0.3),
                           PointElectrique("arrivee_alim", (1, 0.5), label="A", est_arrivee=True)])
    ax = Figure().add_subplot(111)
    dessiner_sur_axe(ax, p)
    z_ouvertures = max(patch.get_zorder() for patch in ax.patches if patch.get_facecolor()[:3] == (1, 1, 1))
    z_ouvertures = max([z_ouvertures] + [l.get_zorder() for l in ax.lines if l.get_color() == "#8e44ad"])
    assert all(t.get_zorder() > z_ouvertures for t in ax.texts)


def _chambre():
    P = PointElectrique
    return Piece(
        "Chambre", 3.05, 3.73,
        ouvertures=[Ouverture("fenetre_1vantail", "nord", 0.93, 1.2),
                    Ouverture("porte_interieure", "ouest", 0.45, 0.73)],
        electricite=[
            P("prise_simple", (0.48, 3.63), label="Prise", circuit_id="C2", hauteur=0.22),
            P("prise_simple", (2.64, 3.63), label="Prise", circuit_id="C1", hauteur=0.22),
            P("prise_simple", (2.94, 3.30), label="Prise", circuit_id="C1", hauteur=0.22),
            P("prise_simple", (2.94, 1.37), label="Prise", circuit_id="C1", hauteur=0.22),
            P("prise_simple", (0.1, 1.53), label="Prise", circuit_id="C2", hauteur=0.22),
            P("prise_simple", (0.1, 2.32), label="Prise", circuit_id="C2", hauteur=1.71),
            P("interrupteur_simple", (0.1, 1.36), label="Prise", circuit_id="L1", hauteur=1.24),
            P("point_lumineux", (1.52, 1.86), label="Prise", circuit_id="L1", hauteur=2.5),
        ])


def _etiquettes_dessinees(avec_cotes, reperes):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    from plan_elec.rendu import dessiner_sur_axe

    fig = Figure(figsize=(7.2, 8))
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    dessiner_sur_axe(ax, _chambre(), avec_cotes, reperes)
    fig.canvas.draw()
    etiquettes = [t for t in ax.texts if t.get_zorder() == 9]
    return ax, etiquettes


@pytest.mark.parametrize("avec_cotes", [False, True])
def test_etiquettes_ne_se_chevauchent_pas_et_restent_dans_la_piece(avec_cotes):
    from matplotlib.text import Text

    ax, etiquettes = _etiquettes_dessinees(avec_cotes, reperes=True)
    assert len(etiquettes) == 8
    inv = ax.transData.inverted()
    rects = []
    for t in etiquettes:
        bb = Text.get_window_extent(t)  # texte seul, sans la flèche du repère
        (x0, y0), (x1, y1) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
        rects.append((x0, y0, x1, y1))
        assert -0.05 <= x0 and x1 <= 3.05 + 0.05 and -0.05 <= y0 and y1 <= 3.73 + 0.05, (t.get_text(), rects[-1])
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert min(a[2], b[2]) <= max(a[0], b[0]) or min(a[3], b[3]) <= max(a[1], b[1]), (a, b)


def test_reperes_pointilles_noirs_optionnels():
    _, avec = _etiquettes_dessinees(False, reperes=True)
    _, sans = _etiquettes_dessinees(False, reperes=False)
    assert all(t.arrow_patch is not None for t in avec)
    assert all(t.arrow_patch is None for t in sans)
    fleche = avec[0].arrow_patch
    assert fleche.get_edgecolor()[:3] == (0, 0, 0) and fleche.get_linewidth() <= 0.6
    assert fleche.get_linestyle() != "-"  # pointillé


def test_figure_suit_les_proportions_de_la_piece():
    from PIL import Image

    from plan_elec.rendu import dessiner_piece

    larges, hauts = BytesIO(), BytesIO()
    dessiner_piece(Piece("L", 8, 3), larges, avec_cotes=True)
    dessiner_piece(Piece("H", 3, 8), hauts, avec_cotes=True)
    wl, hl = Image.open(BytesIO(larges.getvalue())).size
    wh, hh = Image.open(BytesIO(hauts.getvalue())).size
    assert wl / hl > 1.2 and wh / hh < 1.0


def test_chaque_type_du_catalogue_a_un_symbole_et_une_etiquette():
    from matplotlib.figure import Figure

    from plan_elec.domaine import TYPES_ELEC
    from plan_elec.rendu.symboles import tracer_appareillage

    for type_ in TYPES_ELEC:
        ax = Figure().add_subplot(111)
        etiquette = tracer_appareillage(ax, PointElectrique(type_, (1, 1), label="X"))
        assert etiquette.texte and (ax.patches or ax.lines), type_
