"""Placement automatique des étiquettes de l'appareillage.

Chaque étiquette teste plusieurs positions autour de son symbole et retient celle qui
chevauche le moins les autres textes (cotations, NORD/SUD…, autres étiquettes), les
symboles et les bords du plan. Un fin pointillé noir peut relier l'étiquette à son
élément (option `reperes`).
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

from matplotlib.backends.backend_agg import RendererAgg

ZORDER_ETIQUETTE = 9  # au-dessus des ouvertures (4-5), sous les cotations (10)
# Fond blanc translucide : un trait (fenêtre, circuit) ne barre pas le texte
FOND_ETIQUETTE = dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.75)
TAILLE_POLICE = 7
DEMI_SYMBOLE = 0.13  # zone réservée autour de chaque symbole (m)

# (dx, dy, ha, va) : écart du coin d'ancrage du texte par rapport à l'élément (m).
# Du plus proche au plus éloigné ; en cas d'égalité de score, le premier l'emporte.
CANDIDATS = [
    (0.14, 0.10, "left", "bottom"),
    (0.14, -0.10, "left", "top"),
    (-0.14, 0.10, "right", "bottom"),
    (-0.14, -0.10, "right", "top"),
    (0.45, 0.35, "left", "bottom"),
    (0.45, -0.35, "left", "top"),
    (-0.45, 0.35, "right", "bottom"),
    (-0.45, -0.35, "right", "top"),
    (0.0, 0.40, "center", "bottom"),
    (0.0, -0.40, "center", "top"),
    (0.75, 0.0, "left", "center"),
    (-0.75, 0.0, "right", "center"),
    (0.8, 0.65, "left", "bottom"),
    (0.8, -0.65, "left", "top"),
    (-0.8, 0.65, "right", "bottom"),
    (-0.8, -0.65, "right", "top"),
    (0.0, 0.85, "center", "bottom"),
    (0.0, -0.85, "center", "top"),
    (1.2, 0.0, "left", "center"),
    (-1.2, 0.0, "right", "center"),
]

Rect = Tuple[float, float, float, float]  # x0, y0, x1, y1 (données)


@dataclass
class Etiquette:
    texte: str
    position: Tuple[float, float]  # élément repéré
    couleur: str = "#2c3e50"


def _recouvrement(a: Rect, b: Rect) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _rect_donnees(ax, artiste, renderer) -> Rect:
    bb = artiste.get_window_extent(renderer)
    (x0, y0), (x1, y1) = ax.transData.inverted().transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
    return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def _rect_candidat(pos, cand, taille) -> Rect:
    dx, dy, ha, va = cand
    w, h = taille
    x = pos[0] + dx - (0 if ha == "left" else w if ha == "right" else w / 2)
    y = pos[1] + dy - (0 if va == "bottom" else h if va == "top" else h / 2)
    return (x, y, x + w, y + h)


def placer_etiquettes(
    ax, etiquettes: List[Etiquette], reperes: bool = False, interieur: Optional[Rect] = None
) -> None:
    """Dessine les étiquettes en évitant les chevauchements ; `reperes` ajoute le pointillé.

    `interieur` (x0, y0, x1, y1) : intérieur de la pièce ; sortir sur les murs est pénalisé.

    À appeler une fois limites et aspect de l'axe fixés (les tailles en mètres en dépendent).
    """
    if not etiquettes:
        return
    fig = ax.figure
    ax.apply_aspect()
    renderer = RendererAgg(int(fig.bbox.width) + 1, int(fig.bbox.height) + 1, fig.dpi)

    # Obstacles : textes déjà présents (cotations, orientation…) et symboles
    obstacles: List[Rect] = []
    for t in ax.texts:
        if t.get_text().strip():
            obstacles.append(_rect_donnees(ax, t, renderer))
        elif getattr(t, "arrow_patch", None) is not None:  # flèche de cote (texte vide)
            (x0, y0), (x1, y1) = t.xy, t.xyann
            obstacles.append((min(x0, x1) - 0.03, min(y0, y1) - 0.03,
                              max(x0, x1) + 0.03, max(y0, y1) + 0.03))
    for e in etiquettes:
        x, y = e.position
        obstacles.append((x - DEMI_SYMBOLE, y - DEMI_SYMBOLE, x + DEMI_SYMBOLE, y + DEMI_SYMBOLE))

    xmin, xmax = ax.get_xlim()
    ylim = ax.get_ylim()
    ymin, ymax = min(ylim), max(ylim)
    cadre = (xmin, ymin, xmax, ymax)

    for e in etiquettes:
        # Mesure du texte (en mètres) avec un texte temporaire
        temp = ax.text(0, 0, e.texte, fontsize=TAILLE_POLICE, weight="bold", bbox=FOND_ETIQUETTE)
        r = _rect_donnees(ax, temp, renderer)
        temp.remove()
        taille = (r[2] - r[0] + 0.04, r[3] - r[1] + 0.04)

        meilleur: Optional[Tuple[float, tuple, Rect]] = None
        for cand in CANDIDATS:
            rc = _rect_candidat(e.position, cand, taille)
            score = sum(_recouvrement(rc, o) for o in obstacles)
            aire = taille[0] * taille[1]
            hors = aire - _recouvrement(rc, cadre)  # partie en dehors du plan
            score += 3 * hors
            if interieur is not None:  # éviter l'épaisseur des murs
                score += 1.5 * (aire - _recouvrement(rc, interieur))
            if meilleur is None or score < meilleur[0] - 1e-12:
                meilleur = (score, cand, rc)
            if score == 0:
                break
        _, (dx, dy, ha, va), rc = meilleur

        arrowprops = None
        if reperes:
            arrowprops = dict(
                arrowstyle="-",
                color="black",
                lw=0.5,
                linestyle=(0, (1, 2)),  # pointillé fin
                shrinkA=0,
                shrinkB=2,
                relpos=(0 if ha == "left" else 1 if ha == "right" else 0.5,
                        0 if va == "bottom" else 1 if va == "top" else 0.5),
            )
        ax.annotate(
            e.texte,
            xy=e.position,
            xytext=(e.position[0] + dx, e.position[1] + dy),
            textcoords="data",
            ha=ha,
            va=va,
            fontsize=TAILLE_POLICE,
            color=e.couleur,
            weight="bold",
            zorder=ZORDER_ETIQUETTE,
            bbox=FOND_ETIQUETTE,
            arrowprops=arrowprops,
        )
        obstacles.append(rc)
