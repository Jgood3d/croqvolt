"""Rendu complet d'une pièce : sur un axe Matplotlib (GUI, PDF) ou en PNG."""

import matplotlib.patches as patches
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from ..domaine import EPAISSEUR_MUR, Piece, verifier_volumes
from .cotations import ajouter_cotations_piece
from .etiquettes import placer_etiquettes
from .elements import (
    tracer_liaisons_circuits,
    tracer_orientation_murs,
    tracer_ouvertures,
    tracer_points_eau,
    tracer_volumes_eau,
)
from .symboles import tracer_appareillage

def graduations(longueur: float):
    """Positions des graduations d'un axe, de 0 à `longueur` (pas adapté à la taille)."""
    pas = 0.5 if longueur <= 3 else 1.0 if longueur <= 12 else 2.0
    valeurs, v = [], 0.0
    while v <= longueur + 1e-9:
        valeurs.append(round(v, 2))
        v += pas
    return valeurs


def _tracer_axes(ax, piece: Piece) -> None:
    """Axes X (vers l'est) et Y (vers le nord), gradués en mètres depuis le coin sud-ouest."""
    gx, gy = graduations(piece.largeur), graduations(piece.longueur)
    ax.set_xticks(gx)
    ax.set_xticklabels([f"{v:g}" for v in gx], fontsize=8)
    ax.set_yticks(gy)
    ax.set_yticklabels([f"{v:g}" for v in gy], fontsize=8)
    ax.set_xlabel("Axe X (m)  →  vers l'est", fontsize=9, weight="bold")
    ax.set_ylabel("Axe Y (m)  →  vers le nord", fontsize=9, weight="bold")


def _tracer_murs(ax, piece: Piece) -> None:
    ep = EPAISSEUR_MUR
    ax.add_patch(
        patches.Rectangle(
            (-ep, -ep),
            piece.largeur + 2 * ep,
            piece.longueur + 2 * ep,
            color="#bdc3c7",
            zorder=1,
        )
    )
    ax.add_patch(
        patches.Rectangle((0, 0), piece.largeur, piece.longueur, color="white", zorder=2)
    )
    ax.add_patch(
        patches.Rectangle(
            (0, 0),
            piece.largeur,
            piece.longueur,
            edgecolor="black",
            facecolor="none",
            lw=2,
            zorder=3,
        )
    )


def dessiner_sur_axe(ax, piece: Piece, avec_cotes: bool = False, reperes: bool = False):
    """Dessine la pièce complète sur un axe Matplotlib. Retourne la liste des anomalies.

    Si `avec_cotes` est vrai, ajoute les cotations (dimensions, ouvertures, coordonnées).
    Si `reperes` est vrai, chaque étiquette est reliée à son élément par un fin pointillé noir.
    """
    _tracer_murs(ax, piece)
    tracer_orientation_murs(ax, piece)
    tracer_ouvertures(ax, piece)
    tracer_volumes_eau(ax, piece)
    tracer_points_eau(ax, piece)
    tracer_liaisons_circuits(ax, piece)

    anomalies = verifier_volumes(piece)
    ids_non_conformes = {id(a[0]) for a in anomalies}
    etiquettes = []
    for el in piece.electricite:
        etiquettes.append(tracer_appareillage(ax, el, id(el) in ids_non_conformes))

    if avec_cotes:
        ajouter_cotations_piece(ax, piece)
        marge_bas_gauche, marge_haut_droite = 1.0, 0.7
    else:
        marge_bas_gauche = marge_haut_droite = 0.5
    ax.set_xlim(-marge_bas_gauche, piece.largeur + marge_haut_droite)
    ax.set_ylim(-marge_bas_gauche, piece.longueur + marge_haut_droite)
    ax.set_aspect("equal")
    _tracer_axes(ax, piece)
    ax.grid(True, linestyle=":", alpha=0.3)
    ax.set_title(f"Plan Électrique : {piece.nom}", fontsize=10, weight="bold")
    placer_etiquettes(ax, etiquettes, reperes, (0, 0, piece.largeur, piece.longueur))  # en dernier : dépend de la mise en page
    return anomalies


def dessiner_piece(piece: Piece, chemin_sortie, avec_cotes: bool = False, reperes: bool = False):
    """Rend la pièce en PNG. `chemin_sortie` peut être un chemin ou un objet fichier (BytesIO).

    La figure suit les proportions de la pièce (peu de marges perdues) : placée à ~18 cm de
    large, les textes (7 pt) gardent leur taille réelle.
    """
    marge = 1.7 if avec_cotes else 1.0
    largeur_po = 7.2
    hauteur_po = largeur_po * (piece.longueur + marge) / (piece.largeur + marge) + 1.2
    fig = Figure(figsize=(largeur_po, min(max(hauteur_po, 4.5), 10.0)))
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    dessiner_sur_axe(ax, piece, avec_cotes, reperes)
    fig.savefig(chemin_sortie, bbox_inches="tight", dpi=300, format="png")
