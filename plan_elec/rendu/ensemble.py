"""Plan d'ensemble d'un niveau : pièces assemblées, appareillage et circuits."""

from contextlib import contextmanager

import matplotlib.patches as patches
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.transforms import Affine2D

from ..domaine import (
    EPAISSEUR_MUR,
    ProjetLogement,
    chaines_circuits,
    format_nombre,
    libelle_niveau,
    pieces_placees,
    positions_affichage,
    rectangle,
)
from .elements import COULEURS_CIRCUITS, tracer_ouvertures, tracer_points_eau
from .symboles import tracer_appareillage

MARGE = 0.8  # m autour du logement


@contextmanager
def _decale(ax, origine):
    """Les objets tracés dans ce bloc, en coordonnées de pièce, sont déplacés à `origine`."""
    avant = {id(a) for a in ax.get_children()}
    yield
    transformation = Affine2D().translate(*origine) + ax.transData
    for artiste in ax.get_children():
        if id(artiste) not in avant:
            artiste.set_transform(transformation)


def cadre_ensemble(placees):
    """(x0, y0, x1, y1) contenant toutes les pièces et une marge."""
    rects = [rectangle(p, o) for p, o in placees] or [(0, 0, 5, 4)]
    return (
        min(r[0] for r in rects) - MARGE, min(r[1] for r in rects) - MARGE,
        max(r[2] for r in rects) + MARGE, max(r[3] for r in rects) + MARGE,
    )


def _tracer_circuits(ax, projet, origines):
    """Un trait par circuit, avec la même couleur dans toutes les pièces ; légende."""
    legende = []
    for i, (cid, chaines) in enumerate(chaines_circuits(projet).items()):
        couleur, visible = COULEURS_CIRCUITS[i % len(COULEURS_CIRCUITS)], False
        for chaine in chaines:
            for (p, a), (q, b) in zip(chaine, chaine[1:]):
                op, oq = origines.get(id(p)), origines.get(id(q))
                if op is None or oq is None:
                    continue  # l'autre bout est à un autre niveau
                ax.plot([op[0] + a.position[0], oq[0] + b.position[0]],
                        [op[1] + a.position[1], oq[1] + b.position[1]],
                        color=couleur, ls=":", lw=1.5, alpha=0.9, zorder=5)
                visible = True
        if visible:
            legende.append(Line2D([], [], color=couleur, ls=":", lw=1.5, label=cid))
    if legende:
        ax.legend(handles=legende, title="Circuits", loc="upper left", bbox_to_anchor=(1.01, 1),
                  fontsize=8, title_fontsize=8, borderaxespad=0)


def dessiner_ensemble(ax, projet: ProjetLogement, niveau: int, avec_circuits: bool = True,
                      en_attente: bool = True):
    """Dessine un niveau. `en_attente` : montrer aussi les pièces pas encore placées, estompées.

    Retourne les pièces dessinées avec leur origine."""
    placees = positions_affichage(projet, niveau) if en_attente else pieces_placees(projet, niveau)
    ep = EPAISSEUR_MUR
    for piece, (x, y) in placees:
        l, h = piece.largeur, piece.longueur
        attente = piece.origine is None
        # Tous les murs sous tous les intérieurs : un mur ne recouvre jamais une pièce voisine.
        ax.add_patch(patches.Rectangle((x - ep, y - ep), l + 2 * ep, h + 2 * ep,
                                       color="#e3e6e8" if attente else "#bdc3c7", zorder=1))
        ax.add_patch(patches.Rectangle((x, y), l, h, facecolor="white", zorder=2,
                                       edgecolor="#95a5a6" if attente else "black",
                                       ls="--" if attente else "-", lw=1.2))
        with _decale(ax, (x, y)):
            tracer_ouvertures(ax, piece)
            tracer_points_eau(ax, piece, avec_noms=False)
            for el in piece.electricite:
                tracer_appareillage(ax, el)
        texte = f"{piece.nom}\n{format_nombre(l)} × {format_nombre(h)} m"
        # En haut à gauche et sous les symboles : le centre est souvent pris par un plafonnier.
        ax.text(x + 0.25, y + h - 0.3, texte + ("\n(à placer)" if attente else ""),
                fontsize=8, ha="left", va="top", zorder=4.5, clip_on=True,
                color="#95a5a6" if attente else "#2c3e50",
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.7))
    if avec_circuits:
        _tracer_circuits(ax, projet, {id(p): o for p, o in placees})
    x0, y0, x1, y1 = cadre_ensemble(placees)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xlabel("mètres  →  vers l'est", fontsize=9)
    ax.set_ylabel("mètres  →  vers le nord", fontsize=9)
    ax.tick_params(labelsize=8)
    ax.grid(True, linestyle=":", alpha=0.3)
    ax.set_title(f"Plan d'ensemble : {libelle_niveau(niveau)}", fontsize=10, weight="bold")
    return placees


def dessiner_ensemble_png(projet: ProjetLogement, niveau: int, sortie) -> None:
    """Niveau en PNG 300 dpi (chemin ou objet fichier), pièces placées seulement."""
    x0, y0, x1, y1 = cadre_ensemble(pieces_placees(projet, niveau))
    largeur_po = 7.2
    hauteur_po = min(max(largeur_po * (y1 - y0) / (x1 - x0) + 1.0, 3.5), 9.5)
    fig = Figure(figsize=(largeur_po, hauteur_po))
    FigureCanvasAgg(fig)
    dessiner_ensemble(fig.add_subplot(111), projet, niveau, en_attente=False)
    fig.savefig(sortie, bbox_inches="tight", dpi=300, format="png")
