"""Symboles de l'appareillage électrique (prise, interrupteur, point lumineux, arrivée, tableau, sortie de câble).

Les fonctions dessinent le symbole et renvoient l'`Etiquette` à placer ensuite
(voir `etiquettes.placer_etiquettes`), une fois la mise en page de l'axe connue.
"""

import matplotlib.patches as patches

from ..domaine import CATALOGUE_ELEC, PointElectrique
from .etiquettes import Etiquette

R = 0.10  # demi-taille d'un symbole (m)


def _texte(el: PointElectrique, avec_hauteur: bool = False) -> str:
    texte = f"{el.label} ({el.circuit_id})" if el.circuit_id else el.label
    if avec_hauteur:
        texte += f"\nh = {el.hauteur:g} m"
    return texte


def tracer_arrivee(ax, el: PointElectrique, x: float, y: float, est_erreur: bool) -> Etiquette:
    ax.add_patch(
        patches.Rectangle((x - R, y - R), 2 * R, 2 * R, color="#c0392b", zorder=6)
    )
    ax.plot(x, y, "w*", markersize=7, zorder=7)
    prov_txt = f"\n({el.provenance})" if el.provenance else ""
    return Etiquette(f"ARRIVÉE {el.circuit_id}{prov_txt}", (x, y), "#c0392b")


def tracer_prise(ax, el: PointElectrique, x: float, y: float, est_erreur: bool) -> Etiquette:
    color = "#c0392b" if est_erreur else "#d35400"
    ax.add_patch(
        patches.Arc(
            (x, y), 2 * R, 2 * R, angle=0, theta1=0, theta2=180,
            color=color, lw=1.5, zorder=6,
        )
    )
    ax.plot([x - R, x + R], [y, y], color=color, lw=1.5, zorder=6)
    ax.plot([x, x], [y, y + R * 1.2], color=color, lw=1.5, zorder=6)
    return Etiquette(_texte(el, True), (x, y), "red" if est_erreur else "#2c3e50")


def tracer_interrupteur(ax, el: PointElectrique, x: float, y: float, est_erreur: bool) -> Etiquette:
    ax.add_patch(
        patches.Circle((x, y), R * 0.7, color="#8e44ad", fill=False, lw=1.5, zorder=6)
    )
    ax.plot([x, x + R * 1.2], [y, y + R * 1.2], color="#8e44ad", lw=1.5, zorder=6)
    return Etiquette(_texte(el, True), (x, y))


def tracer_point_lumineux(ax, el: PointElectrique, x: float, y: float, est_erreur: bool) -> Etiquette:
    ax.add_patch(
        patches.Circle((x, y), R, color="#f39c12", fill=False, lw=1.5, zorder=6)
    )
    d = R * 0.707
    ax.plot([x - d, x + d], [y - d, y + d], color="#f39c12", lw=1.5, zorder=6)
    ax.plot([x - d, x + d], [y + d, y - d], color="#f39c12", lw=1.5, zorder=6)
    return Etiquette(_texte(el), (x, y))


def tracer_tableau(ax, el: PointElectrique, x: float, y: float, est_erreur: bool) -> Etiquette:
    """Rectangle coupé en diagonale, moitié pleine."""
    color = "#c0392b" if est_erreur else "#2c3e50"
    l, h = 1.6 * R, R
    ax.add_patch(
        patches.Rectangle((x - l, y - h), 2 * l, 2 * h, fc="white", ec=color, lw=1.5, zorder=6)
    )
    ax.add_patch(
        patches.Polygon([(x - l, y - h), (x + l, y - h), (x + l, y + h)], color=color, zorder=6)
    )
    return Etiquette(_texte(el, True), (x, y), "red" if est_erreur else "#2c3e50")


def tracer_sortie_cable(ax, el: PointElectrique, x: float, y: float, est_erreur: bool) -> Etiquette:
    """Carré vide avec un point central."""
    color = "#c0392b" if est_erreur else "#16a085"
    c = R * 0.8
    ax.add_patch(patches.Rectangle((x - c, y - c), 2 * c, 2 * c, fc="white", ec=color, lw=1.5, zorder=6))
    ax.add_patch(patches.Circle((x, y), R * 0.25, color=color, zorder=6))
    return Etiquette(_texte(el, True), (x, y), "red" if est_erreur else "#2c3e50")


SYMBOLES = {
    "sortie_cable": tracer_sortie_cable,
    "prise": tracer_prise,
    "interrupteur": tracer_interrupteur,
    "point_lumineux": tracer_point_lumineux,
    "arrivee": tracer_arrivee,
    "tableau": tracer_tableau,
}


def tracer_appareillage(ax, el: PointElectrique, est_erreur: bool = False) -> Etiquette:
    """Dessine le symbole de `el` (et un disque rouge s'il est signalé en anomalie).

    Retourne l'étiquette à placer."""
    x, y = el.position
    if est_erreur:
        ax.add_patch(
            patches.Circle((x, y), 0.25, color="red", alpha=0.4, zorder=5, lw=2)
        )
    symbole = "arrivee" if el.est_arrivee else CATALOGUE_ELEC[el.type].symbole
    return SYMBOLES[symbole](ax, el, x, y, est_erreur)
