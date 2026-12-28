"""Tracés des éléments d'une pièce : orientation, ouvertures, volumes d'eau, circuits."""

import math

import matplotlib.patches as patches

from ..domaine import (
    CATALOGUE_OUVERTURES,
    EPAISSEUR_MUR,
    Piece,
    axe_vitrage,
    circuits_ordonnes,
    geometrie_porte,
    libelle,
    normale,
    rayons_volumes,
    segment_ouverture,
)


def tracer_orientation_murs(ax, piece: Piece):
    """Affiche les indications cardinales sur les murs (décalées pour ne pas chevaucher les axes)."""
    l, h = piece.largeur, piece.longueur

    ax.text(
        l / 2,
        h - 0.25,
        "NORD",
        fontsize=8,
        weight="bold",
        ha="center",
        va="top",
        color="#2c3e50",
        zorder=8,  # lisible même sous une ouverture
    )
    ax.text(
        l / 2,
        0.25,
        "SUD",
        fontsize=8,
        weight="bold",
        ha="center",
        va="bottom",
        color="#2c3e50",
        zorder=8,  # lisible même sous une ouverture
    )
    ax.text(
        0.25,
        h / 2,
        "OUEST",
        fontsize=8,
        weight="bold",
        ha="left",
        va="center",
        color="#2c3e50",
        zorder=8,  # lisible même sous une ouverture
        rotation=90,
    )
    ax.text(
        l - 0.25,
        h / 2,
        "EST",
        fontsize=8,
        weight="bold",
        ha="right",
        va="center",
        color="#2c3e50",
        zorder=8,  # lisible même sous une ouverture
        rotation=270,
    )

    # Boussole à l'extérieur de la pièce (coin nord-est) pour ne rien recouvrir
    bx, by = l + 0.4, h - 0.3
    ax.annotate(
        "N",
        xy=(bx, by + 0.25),
        xytext=(bx, by - 0.15),
        arrowprops=dict(
            facecolor="#e74c3c", edgecolor="none", width=2, headwidth=6
        ),
        fontsize=8,
        weight="bold",
        color="#e74c3c",
        ha="center",
        zorder=8,
    )


def tracer_points_eau(ax, piece: Piece, avec_noms: bool = True):
    for p_eau in piece.eau:
        x, y = p_eau.position
        ax.plot(x, y, "bv", markersize=8, zorder=6)
        if avec_noms:
            ax.text(x, y - 0.2, libelle(p_eau.type), fontsize=7, ha="center", color="#2980b9",
                    weight="bold")


def tracer_volumes_eau(ax, piece: Piece):
    for p_eau in piece.eau:
        rayons = rayons_volumes(p_eau.type)
        if rayons:
            r_vol1, r_vol2 = rayons
            ax.add_patch(
                patches.Circle(p_eau.position, r_vol2, color="#f39c12", alpha=0.15, ls="--", lw=1, zorder=2)
            )
            ax.add_patch(
                patches.Circle(p_eau.position, r_vol1, color="#e74c3c", alpha=0.25, ls="-", lw=1.5, zorder=2)
            )


def _quart_de_cercle(centre, a, b, n=24):
    """Points de l'arc de centre `centre` allant de `a` à `b` (à angle droit)."""
    cx, cy = centre
    angles = [math.pi / 2 * i / n for i in range(n + 1)]
    return (
        [cx + (a[0] - cx) * math.cos(t) + (b[0] - cx) * math.sin(t) for t in angles],
        [cy + (a[1] - cy) * math.cos(t) + (b[1] - cy) * math.sin(t) for t in angles],
    )


def tracer_ouvertures(ax, piece: Piece):
    """Brèche dans toute l'épaisseur du mur, puis vitrage ou battant de porte."""
    for o in piece.ouvertures:
        (x0, y0), (x1, y1) = segment_ouverture(piece, o.mur, o.position, o.largeur)
        nx, ny = normale(o.mur)
        ep, bord = EPAISSEUR_MUR + 0.03, 0.03  # déborde pour couvrir les traits des murs
        coins = [(x0 + nx * bord, y0 + ny * bord), (x1 + nx * bord, y1 + ny * bord),
                 (x1 - nx * ep, y1 - ny * ep), (x0 - nx * ep, y0 - ny * ep)]
        ax.add_patch(patches.Polygon(coins, color="white", zorder=4, lw=0))
        if CATALOGUE_OUVERTURES[o.type].trace == "vitrage":
            (xa, ya), (xb, yb) = axe_vitrage(piece, o)
            ax.plot([xa, xb], [ya, yb], color="#2980b9", lw=2, zorder=5)
        else:
            gond, ouvert, ferme = geometrie_porte(piece, o)
            ax.plot([gond[0], ouvert[0]], [gond[1], ouvert[1]], color="#8e44ad", lw=1.5, zorder=5)
            ax.plot(*_quart_de_cercle(gond, ouvert, ferme), color="#8e44ad", ls="--", lw=1, zorder=5)


COULEURS_CIRCUITS = ("#e67e22", "#27ae60", "#2980b9", "#8e44ad", "#16a085", "#d35400")


def tracer_liaisons_circuits(ax, piece: Piece):
    # Même ordre de câblage que l'estimation de longueur de câble.
    for i, points in enumerate(circuits_ordonnes(piece).values()):
        for a, b in zip(points, points[1:]):
            (xa, ya), (xb, yb) = a.position, b.position
            ax.plot([xa, xb], [ya, yb], color=COULEURS_CIRCUITS[i % len(COULEURS_CIRCUITS)],
                    ls=":", lw=1.5, zorder=5, alpha=0.8)
