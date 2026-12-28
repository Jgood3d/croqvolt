from PyQt6.QtWidgets import (
    QComboBox, QFormLayout, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout,
)

from ..domaine import (
    CATALOGUE_EAU,
    ErreurSaisie,
    PointEau,
    libelle,
    lire_nombre,
    valider_position,
)
from .onglet_base import OngletElements


class OngletEau(OngletElements):
    TITRE = "Eau"
    COLLECTION = "eau"
    ACCROCHE_MURS = False  # la position est celle de l'arrivée d'eau

    def __init__(self, fenetre):
        super().__init__(fenetre)
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.c_type = QComboBox()
        for code, type_ in CATALOGUE_EAU.items():
            self.c_type.addItem(type_.libelle, code)
        self.t_x = QLineEdit("1.0")
        self.t_y = QLineEdit("1.0")

        btn_ajout = QPushButton("💧 Ajouter Point d'Eau")
        btn_ajout.clicked.connect(self.ajouter)

        form.addRow("Type d'eau :", self.c_type)
        form.addRow(self.creer_bouton_placer())
        form.addRow("Pos X (m) :", self.t_x)
        form.addRow("Pos Y (m) :", self.t_y)
        form.addRow(btn_ajout)
        layout.addLayout(form)

        self.liste = QListWidget()
        self.liste.itemClicked.connect(self.clic_liste)
        layout.addWidget(QLabel("Points d'eau configurés :"))
        layout.addWidget(self.liste)

        btn_suppr = QPushButton("🗑️ Supprimer Sélection")
        btn_suppr.clicked.connect(self.supprimer)
        layout.addWidget(btn_suppr)

    def rafraichir(self):
        self.liste.clear()
        for pt in self.piece.eau:
            self.liste.addItem(
                f"{libelle(pt.type)} @ ({pt.position[0]}, {pt.position[1]})"
            )

    def ajouter(self):
        p = self.piece
        try:
            x = lire_nombre(self.t_x.text(), "Pos X")
            y = lire_nombre(self.t_y.text(), "Pos Y")
            valider_position(x, y, p.largeur, p.longueur, "Point d'eau")
        except ErreurSaisie as exc:
            self.erreur_saisie(exc)
            return
        self.ajouter_element(PointEau(self.c_type.currentData(), (x, y)))

    def creer(self, cible):
        return PointEau(self.c_type.currentData(), cible.valeur)
