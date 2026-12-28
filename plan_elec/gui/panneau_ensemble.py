import math

import matplotlib.patches as patches
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
)

from ..domaine import (
    NIVEAUX,
    ErreurSaisie,
    accrocher_piece,
    chevauchements,
    format_nombre,
    libelle_niveau,
    lire_nombre,
    pieces_placees,
    rectangle,
)
from ..rendu import dessiner_ensemble
from .toile import COULEUR, Toile

SEUIL_GLISSER = 4  # px


class PanneauEnsemble(Toile):
    """Pièces d'un niveau à assembler à la souris."""

    MARGE_DROITE = 0.9  # place de la légende des circuits

    def __init__(self, fenetre):
        super().__init__()
        self.fenetre = fenetre
        self.dessinees = []  # [(pièce, origine)]
        self._vue = None
        self._oublier()

        ligne = QHBoxLayout()
        ligne.addWidget(QLabel("Niveau :"))
        self.c_niveau = QComboBox()
        for n in NIVEAUX:
            self.c_niveau.addItem(libelle_niveau(n), n)
        self.c_niveau.setCurrentIndex(NIVEAUX.index(0))
        self.c_niveau.currentIndexChanged.connect(self.actualiser)
        ligne.addWidget(self.c_niveau)
        self.chk_circuits = QCheckBox("Afficher les circuits")
        self.chk_circuits.setChecked(True)
        self.chk_circuits.toggled.connect(self.actualiser)
        ligne.addWidget(self.chk_circuits)
        ligne.addStretch()
        ligne.addWidget(QLabel("Hauteur d'un étage, plancher compris (m) :"))
        self.t_etage = QLineEdit()
        self.t_etage.setMaximumWidth(60)
        self.t_etage.setToolTip("Ajoutée aux câbles qui passent d'un niveau à l'autre.")
        self.t_etage.editingFinished.connect(self.appliquer_etage)
        ligne.addWidget(self.t_etage)
        self.disposition.insertLayout(0, ligne)

        aide = QLabel(
            "Glisser une pièce : la placer (elle se colle à ses voisines ; Maj : libre). Clic :"
            " la choisir. Double-clic : ouvrir son plan. Le niveau se règle dans l'onglet Dimensions."
        )
        aide.setWordWrap(True)
        aide.setStyleSheet("color: #666; font-size: 11px;")
        self.disposition.addWidget(aide)
        self.lbl_statut = QLabel()
        self.lbl_statut.setWordWrap(True)
        self.lbl_statut.setTextFormat(Qt.TextFormat.PlainText)
        self.disposition.addWidget(self.lbl_statut)

        for evenement, methode in (
            ("button_press_event", self.appuyer),
            ("motion_notify_event", self.bouger),
            ("button_release_event", self.relacher),
        ):
            self.canvas.mpl_connect(evenement, methode)

    @property
    def niveau(self) -> int:
        return self.c_niveau.currentData()

    # --- affichage ----------------------------------------------------
    def actualiser(self, *_):
        """Redessine si l'onglet est visible ; sinon ce sera fait à son ouverture."""
        projet = self.fenetre.projet
        self.t_etage.setText(format_nombre(projet.hauteur_etage))
        if not self.isVisible():
            return
        vue = (self.niveau, len(projet.pieces))
        zoom = (self.ax.get_xlim(), self.ax.get_ylim()) if vue == self._vue else None
        self.ax.clear()
        self.dessinees = dessiner_ensemble(self.ax, projet, self.niveau, self.chk_circuits.isChecked())
        for piece, origine in self.dessinees:
            if piece is self.fenetre.piece_active:
                self.ax.add_patch(self._cadre(piece, origine, fill=False, zorder=7))
        # Garder la vue en cours tant qu'elle contient toutes les pièces.
        if zoom and self._tout_visible(*zoom):
            self.ax.set_xlim(zoom[0])
            self.ax.set_ylim(zoom[1])
        else:
            self.toolbar.update()
        self._vue = vue
        self.canvas.draw()
        self._maj_statut()

    def _tout_visible(self, xlim, ylim) -> bool:
        return all(
            xlim[0] <= x0 and x1 <= xlim[1] and ylim[0] <= y0 and y1 <= ylim[1]
            for x0, y0, x1, y1 in (rectangle(p, o) for p, o in self.dessinees)
        )

    def _maj_statut(self):
        projet = self.fenetre.projet
        lignes = [f"⚠ « {p.nom} » et « {q.nom} » se chevauchent" for p, q in chevauchements(projet)]
        a_placer = [p.nom for p in projet.pieces if p.origine is None]
        if a_placer:
            lignes.append(
                f"À placer pour calculer les longueurs entre pièces : {', '.join(a_placer)}"
            )
        self.lbl_statut.setText("\n".join(lignes) or "Toutes les pièces sont placées.")
        self.lbl_statut.setStyleSheet(
            f"color: {'#c05000' if lignes else 'green'}; font-weight: bold;"
        )

    @staticmethod
    def _cadre(piece, origine, **style):
        return patches.Rectangle(origine, piece.largeur, piece.longueur, ec=COULEUR, lw=2.5, **style)

    # --- souris -------------------------------------------------------
    def _oublier(self):
        self.piece = None
        self.depart = None  # pixels
        self.ecart = (0.0, 0.0)  # du curseur à l'origine de la pièce (m)
        self.glisse = False

    def piece_sous(self, event):
        x, y = self.metres(event)
        for piece, origine in reversed(self.dessinees):
            x0, y0, x1, y1 = rectangle(piece, origine)
            if x0 <= x <= x1 and y0 <= y <= y1:
                return piece, origine
        return None, None

    def _viser(self, event):
        x, y = self.metres(event)
        libre = bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)
        voisines = [
            (p, o) for p, o in pieces_placees(self.fenetre.projet, self.niveau) if p is not self.piece
        ]
        return accrocher_piece(self.piece, x + self.ecart[0], y + self.ecart[1], voisines, libre)

    def appuyer(self, event):
        if event.button != 1 or event.inaxes is not self.ax or self.toolbar.mode:
            return
        if not self.fenetre.valider_saisie_en_cours():
            return
        piece, origine = self.piece_sous(event)
        if piece is None:
            return
        if event.dblclick:
            self._oublier()
            self.fenetre.ouvrir_plan_de(piece)
            return
        x, y = self.metres(event)
        self.piece, self.depart = piece, (event.x, event.y)
        self.ecart = (origine[0] - x, origine[1] - y)

    def bouger(self, event):
        if self.piece is None:
            if not self.toolbar.mode:
                survol = event.inaxes is self.ax and self.piece_sous(event)[0] is not None
                self.canvas.setCursor(
                    Qt.CursorShape.OpenHandCursor if survol else Qt.CursorShape.ArrowCursor
                )
            return
        dx, dy = event.x - self.depart[0], event.y - self.depart[1]
        if not self.glisse and math.hypot(dx, dy) < self.pixels(SEUIL_GLISSER):
            return
        self.glisse = True
        self.canvas.setCursor(Qt.CursorShape.ClosedHandCursor)
        piece, origine = self.piece, self._viser(event)

        def creer(ax):
            return [ax.add_patch(self._cadre(piece, origine, fc=(0, 0.47, 0.83, 0.25), zorder=20))]

        self.montrer_apercu(creer)

    def relacher(self, event):
        if event.button != 1 or self.piece is None:
            return
        piece, glisse = self.piece, self.glisse
        cible = self._viser(event) if glisse else None
        self._oublier()
        self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        index = next((i for i, p in enumerate(self.fenetre.projet.pieces) if p is piece), None)
        if index is None:  # projet remplacé pendant le geste (Ctrl+Z)
            self.montrer_apercu()
            return
        if glisse and cible != piece.origine:
            self.fenetre.enregistrer()
            piece.origine = cible
        elif piece is self.fenetre.piece_active:
            self.montrer_apercu()
            return
        self.fenetre.appliquer_etat((self.fenetre.projet, index))

    def abandonner(self) -> bool:
        en_cours = self.piece is not None
        self._oublier()
        if en_cours:
            self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
            self.montrer_apercu()
        return en_cours

    # --- réglage ------------------------------------------------------
    def appliquer_etage(self) -> bool:
        projet = self.fenetre.projet
        try:
            h = lire_nombre(self.t_etage.text(), "Hauteur d'un étage")
            if not 1.8 <= h <= 7:
                raise ErreurSaisie("Hauteur d'un étage : entre 1,8 et 7 m.")
        except ErreurSaisie as exc:
            self.t_etage.setText(format_nombre(projet.hauteur_etage))
            QMessageBox.warning(self, "Saisie invalide", str(exc))
            return False
        if h != projet.hauteur_etage:
            self.fenetre.enregistrer()
            projet.hauteur_etage = h
            self.fenetre.circuits_modifies()
        return True
