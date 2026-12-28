import traceback

from matplotlib.lines import Line2D
from PyQt6.QtWidgets import QCheckBox, QLabel

from ..avertissement import TEXTE_COURT
from ..domaine import verifier_coherence
from ..rendu import dessiner_sur_axe
from .souris import Souris
from .toile import COULEUR, Toile


class PanneauPlan(Toile):
    """Plan de la pièce active, cotations, statut, avertissement.

    `selection` : élément entouré sur le plan, le même que la ligne choisie dans son onglet."""

    def __init__(self, fenetre):
        super().__init__()
        self.fenetre = fenetre
        self.selection = None
        self._vue = None  # (pièce, dimensions, cotations) du dernier dessin
        self.souris = Souris(self)
        layout = self.disposition

        lbl_aide = QLabel(
            "Clic : sélectionner. Glisser : déplacer (accroche aux murs ; Maj : libre)."
            " Molette : zoom."
        )
        lbl_aide.setWordWrap(True)
        lbl_aide.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(lbl_aide)

        self.chk_cotes = QCheckBox("Afficher les cotations")
        self.chk_cotes.toggled.connect(self.actualiser)
        layout.addWidget(self.chk_cotes)

        self.chk_reperes = QCheckBox("Relier les étiquettes aux éléments (pointillés noirs)")
        self.chk_reperes.setChecked(True)
        self.chk_reperes.toggled.connect(self.actualiser)
        layout.addWidget(self.chk_reperes)

        self.lbl_statut = QLabel("")
        self.lbl_statut.setWordWrap(True)
        layout.addWidget(self.lbl_statut)

        lbl_avert = QLabel(TEXTE_COURT)
        lbl_avert.setWordWrap(True)
        lbl_avert.setStyleSheet(
            "color: #7f3b00; background-color: #fff4e5; border: 1px solid #e0a050;"
            " padding: 4px; font-size: 11px;"
        )
        layout.addWidget(lbl_avert)

    def selectionner(self, element):
        """Entoure `element` et affiche son onglet ; None : plus de sélection."""
        self.selection = element
        self.fenetre.montrer_selection(element)
        self.actualiser()

    def _entourer_selection(self):
        for onglet in self.fenetre.onglets_elements:
            for el in onglet.elements():
                if el is self.selection:
                    (x0, y0), (x1, y1) = onglet.segment(el)
                    if (x0, y0) == (x1, y1):
                        style = dict(marker="o", ms=24, mfc="none", mew=2)
                    else:
                        style = dict(lw=9, alpha=0.35, solid_capstyle="butt")
                    self.ax.add_line(Line2D([x0, x1], [y0, y1], color=COULEUR, zorder=8, **style))

    def actualiser(self, *_):
        """Redessine la pièce active et met à jour le bandeau de statut."""
        piece = self.fenetre.piece_active
        try:
            vue = (
                self.fenetre.index_actif(), piece.largeur, piece.longueur, self.chk_cotes.isChecked()
            )
            # Même plan : garder le zoom en cours. Autre plan : repartir d'une vue entière.
            zoom = (self.ax.get_xlim(), self.ax.get_ylim()) if vue == self._vue else None
            if zoom is None:
                self.toolbar.update()  # oublie les vues de l'ancien plan
            self.ax.clear()
            anomalies = dessiner_sur_axe(
                self.ax, piece, self.chk_cotes.isChecked(), self.chk_reperes.isChecked()
            )
            self._entourer_selection()
            if zoom:
                self.ax.set_xlim(zoom[0])
                self.ax.set_ylim(zoom[1])
            self._vue = vue
            self.canvas.draw()
        except Exception as exc:
            traceback.print_exc()
            self.lbl_statut.setText(f"Erreur de dessin : {exc}")
            self.lbl_statut.setStyleSheet("color: red; font-weight: bold;")
            return

        lignes, couleur = [], "green"
        if anomalies:
            couleur = "red"
            lignes.append(
                f"⚠ {len(anomalies)} anomalie(s) détectée(s) par le contrôle simplifié des volumes"
            )
        else:
            lignes.append(
                "Aucune anomalie détectée par le contrôle simplifié des volumes"
                " (ne vaut pas conformité)"
            )
        incoherences = verifier_coherence(piece)
        if incoherences:
            if couleur == "green":
                couleur = "#c05000"
            lignes.append(
                f"⚠ {len(incoherences)} élément(s) incohérent(s) avec les dimensions :"
                f" {incoherences[0]}" + (" (…)" if len(incoherences) > 1 else "")
            )
        self.lbl_statut.setText("\n".join(lignes))
        self.lbl_statut.setStyleSheet(f"color: {couleur}; font-weight: bold;")
