"""Gestes de la souris sur le plan : sélectionner, déplacer, placer.

- clic sur un élément : il est sélectionné (onglet et ligne correspondants) ;
- glisser : il est déplacé au relâchement (une seule étape d'historique) ;
- mode « Placer sur le plan » d'un onglet : chaque clic ajoute un élément.
Maj enfoncée : placement libre. Échap : abandonner le geste ou quitter le mode.

Pendant le geste, seul un aperçu est redessiné par-dessus l'image du plan : rester fluide
ne dépend donc pas du nombre d'éléments.
"""

import math

from matplotlib.lines import Line2D
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from .toile import COULEUR

RAYON_CLIC = 14  # px (logiques) autour d'un élément
SEUIL_GLISSER = 4  # px (logiques) : en deçà, c'est un clic


def _distance_segment(p, a, b) -> float:
    (px, py), (ax, ay), (bx, by) = p, a, b
    l2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = min(max(((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / l2, 0), 1) if l2 else 0
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay))


class Souris:
    def __init__(self, panneau):
        self.panneau = panneau
        self.fenetre = panneau.fenetre
        self.canvas = panneau.canvas
        self._oublier()
        for evenement, methode in (
            ("button_press_event", self.appuyer),
            ("motion_notify_event", self.bouger),
            ("button_release_event", self.relacher),
            ("axes_leave_event", self._quitter_plan),
        ):
            self.canvas.mpl_connect(evenement, methode)

    # --- outils -------------------------------------------------------
    def _oublier(self):
        self.onglet = None  # onglet de l'élément saisi
        self.element = None
        self.depart = None  # pixels
        self.ecart = (0.0, 0.0)  # du curseur à l'ancre de l'élément (m)
        self.glisse = False

    @staticmethod
    def _libre() -> bool:
        return bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)

    def element_sous(self, event):
        """(onglet, élément) sous le curseur ; les points passent avant les ouvertures."""
        vers_px = self.panneau.ax.transData.transform
        for onglets in self.fenetre.onglets_par_priorite():
            trouves = []
            for onglet in onglets:
                for el in onglet.elements():
                    a, b = (vers_px(p) for p in onglet.segment(el))
                    trouves.append((_distance_segment((event.x, event.y), a, b), onglet, el))
            if trouves:
                d, onglet, el = min(trouves, key=lambda t: t[0])
                if d <= self.panneau.pixels(RAYON_CLIC):
                    return onglet, el
        return None, None

    # --- gestes -------------------------------------------------------
    def appuyer(self, event):
        # Outils loupe / déplacement de la barre Matplotlib actifs : leur laisser la main.
        if event.button != 1 or event.inaxes is not self.panneau.ax or self.panneau.toolbar.mode:
            return
        if not self.fenetre.valider_saisie_en_cours():
            return
        x, y = self.panneau.metres(event)
        actif = self.fenetre.onglet_de_placement()
        if actif:
            actif.placer(x, y, self._libre())
            return
        onglet, el = self.element_sous(event)
        if el is None:
            if self.panneau.selection is not None:
                self.panneau.selectionner(None)
            return
        ax, ay = onglet.ancre(el)
        self.onglet, self.element = onglet, el
        self.depart, self.ecart = (event.x, event.y), (ax - x, ay - y)

    def bouger(self, event):
        x, y = self.panneau.metres(event)
        if self.element is not None:
            dx, dy = event.x - self.depart[0], event.y - self.depart[1]
            if not self.glisse and math.hypot(dx, dy) < self.panneau.pixels(SEUIL_GLISSER):
                return
            self.glisse = True
            self.canvas.setCursor(Qt.CursorShape.ClosedHandCursor)
            self._apercu(self.onglet.viser(
                x + self.ecart[0], y + self.ecart[1], self._libre(), self.element
            ))
            return
        if self.panneau.toolbar.mode or event.inaxes is not self.panneau.ax:
            return
        actif = self.fenetre.onglet_de_placement()
        if actif:
            self.canvas.setCursor(Qt.CursorShape.CrossCursor)
            self._apercu(actif.viser(x, y, self._libre()))
        else:
            survol = self.element_sous(event)[1] is not None
            self.canvas.setCursor(
                Qt.CursorShape.OpenHandCursor if survol else Qt.CursorShape.ArrowCursor
            )

    def relacher(self, event):
        if event.button != 1 or self.element is None:
            return
        onglet, el, glisse, ecart = self.onglet, self.element, self.glisse, self.ecart
        self._oublier()
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        # L'élément peut avoir disparu pendant le geste (Ctrl+Z, changement de pièce).
        if not any(e is el for e in onglet.elements()):
            self.panneau.montrer_apercu()
            return
        if glisse:
            x, y = self.panneau.metres(event)
            cible = onglet.viser(x + ecart[0], y + ecart[1], self._libre(), el)
            self.panneau.selection = el
            if onglet.deplacer(el, cible):  # a déjà redessiné le plan
                self.fenetre.montrer_selection(el)
                return
        self.panneau.selectionner(el)

    def abandonner(self) -> bool:
        """Échap. Vrai si un geste était en cours."""
        en_cours = self.element is not None
        self._oublier()
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        self.panneau.montrer_apercu()
        return en_cours

    # --- aperçu -------------------------------------------------------
    def _quitter_plan(self, _event):
        if self.element is None:
            self.panneau.montrer_apercu()

    def _apercu(self, cible):
        """`cible` : résultat de `onglet.viser`, None si rien ne peut être posé là."""
        if cible is None:
            self.panneau.montrer_apercu()
            return

        def creer(ax):
            (x0, y0), (x1, y1) = cible.segment
            trait = ax.add_line(Line2D([x0, x1], [y0, y1], color=COULEUR, lw=5, marker="o", ms=9,
                                       alpha=0.8, zorder=20))
            a_gauche = (x0 + x1) / 2 > sum(ax.get_xlim()) / 2
            en_haut = (y0 + y1) / 2 > sum(ax.get_ylim()) / 2
            texte = ax.annotate(
                cible.texte, ((x0 + x1) / 2, (y0 + y1) / 2),
                xytext=(-14 if a_gauche else 14, -14 if en_haut else 14),
                textcoords="offset points",
                ha="right" if a_gauche else "left", va="top" if en_haut else "bottom",
                fontsize=9, color="white", zorder=21,
                bbox=dict(boxstyle="round,pad=0.3", fc=COULEUR, ec="none"),
            )
            return trait, texte

        self.panneau.montrer_apercu(creer)
