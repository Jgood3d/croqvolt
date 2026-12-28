from PyQt6.QtWidgets import (
    QComboBox, QFormLayout, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout,
)

from ..domaine import (
    CATALOGUE_OUVERTURES,
    MURS,
    ErreurSaisie,
    Ouverture,
    libelle,
    lire_nombre,
    placer_ouverture,
    segment_ouverture,
    valider_ouverture,
)
from .onglet_base import Cible, OngletElements


class OngletOuvertures(OngletElements):
    TITRE = "Ouvertures"
    COLLECTION = "ouvertures"

    def __init__(self, fenetre):
        super().__init__(fenetre)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.c_type = QComboBox()
        for code, type_ in CATALOGUE_OUVERTURES.items():
            self.c_type.addItem(type_.libelle, code)
        self.c_mur = QComboBox()
        self.c_mur.addItems(list(MURS))
        self.t_pos = QLineEdit("1.0")
        self.t_larg = QLineEdit("0.9")

        form.addRow("Type :", self.c_type)
        form.addRow("Largeur (m) :", self.t_larg)
        form.addRow(self.creer_bouton_placer())
        form.addRow("Mur :", self.c_mur)
        form.addRow("Distance du coin (m) :", self.t_pos)

        btn_ajout = QPushButton("➕ Ajouter Ouverture")
        btn_ajout.clicked.connect(self.ajouter)
        form.addRow(btn_ajout)
        layout.addLayout(form)

        self.liste = QListWidget()
        self.liste.itemClicked.connect(self.clic_liste)
        layout.addWidget(QLabel("Ouvertures configurées :"))
        layout.addWidget(self.liste)

        btn_suppr = QPushButton("🗑️ Supprimer Ouverture Sélectionnée")
        btn_suppr.clicked.connect(self.supprimer)
        layout.addWidget(btn_suppr)

    def rafraichir(self):
        self.liste.clear()
        for o in self.piece.ouvertures:
            self.liste.addItem(f"{libelle(o.type)} - Mur {o.mur} @ {o.position:g} m (L={o.largeur:g} m)")

    def ajouter(self):
        p = self.piece
        try:
            type_o = self.c_type.currentData()
            mur = self.c_mur.currentText()
            pos = lire_nombre(self.t_pos.text(), "Position de l'ouverture")
            larg = lire_nombre(self.t_larg.text(), "Largeur de l'ouverture")
            valider_ouverture(mur, pos, larg, p.largeur, p.longueur)
        except ErreurSaisie as exc:
            self.erreur_saisie(exc)
            return
        self.ajouter_element(Ouverture(type_o, mur, pos, larg))

    # --- souris -------------------------------------------------------
    def segment(self, o):
        return segment_ouverture(self.piece, o.mur, o.position, o.largeur)

    def ancre(self, o):
        (x0, y0), (x1, y1) = self.segment(o)
        return (x0 + x1) / 2, (y0 + y1) / 2

    def viser(self, x, y, libre, element=None):
        largeur = element.largeur if element else self._largeur()
        trouve = placer_ouverture(self.piece, x, y, largeur, libre) if largeur else None
        if trouve is None:
            return None
        mur, pos = trouve
        return Cible(
            trouve, segment_ouverture(self.piece, mur, pos, largeur),
            f"Mur {mur}, à {pos:.2f} m du coin",
        )

    def _largeur(self):
        """Largeur saisie, ou None : l'erreur est signalée au clic, pas pendant le survol."""
        try:
            largeur = lire_nombre(self.t_larg.text())
        except ErreurSaisie:
            return None
        return largeur if largeur > 0 else None

    def creer(self, cible):
        mur, pos = cible.valeur
        return Ouverture(self.c_type.currentData(), mur, pos, self._largeur())

    def placer(self, x, y, libre):
        if self._largeur() is None:
            self.btn_placer.setChecked(False)
            self.erreur_saisie(ErreurSaisie("Largeur de l'ouverture : nombre supérieur à 0 attendu."))
            return
        super().placer(x, y, libre)

    def valeur_actuelle(self, o):
        return o.mur, o.position

    def appliquer_cible(self, o, valeur):
        o.mur, o.position = valeur
