from PyQt6.QtWidgets import QComboBox, QFormLayout, QLineEdit

from ..domaine import (
    HAUTEUR_PLAFOND_DEFAUT,
    NIVEAUX,
    ErreurSaisie,
    libelle_niveau,
    lire_nombre,
    valider_dimensions,
)
from .onglet_base import OngletBase


class OngletDimensions(OngletBase):
    TITRE = "Dimensions"

    def __init__(self, fenetre):
        super().__init__(fenetre)
        form = QFormLayout(self)
        self.txt_nom = QLineEdit("Salon")
        self.txt_largeur = QLineEdit("5.0")
        self.txt_longueur = QLineEdit("4.0")
        self.txt_hauteur = QLineEdit(str(HAUTEUR_PLAFOND_DEFAUT))
        for champ in (self.txt_nom, self.txt_largeur, self.txt_longueur, self.txt_hauteur):
            champ.editingFinished.connect(self.appliquer)

        self.c_niveau = QComboBox()
        for n in NIVEAUX:
            self.c_niveau.addItem(libelle_niveau(n), n)
        self.c_niveau.activated.connect(self.appliquer)

        form.addRow("Nom Pièce :", self.txt_nom)
        form.addRow("Largeur X (m) :", self.txt_largeur)
        form.addRow("Longueur Y (m) :", self.txt_longueur)
        form.addRow("Hauteur sous plafond (m) :", self.txt_hauteur)
        form.addRow("Niveau :", self.c_niveau)

    def rafraichir(self):
        p = self.piece
        self.txt_nom.setText(p.nom)
        self.txt_largeur.setText(str(p.largeur))
        self.txt_longueur.setText(str(p.longueur))
        self.txt_hauteur.setText(str(p.hauteur_plafond))
        self.c_niveau.setCurrentIndex(self.c_niveau.findData(p.niveau))

    def appliquer(self, *_) -> bool:
        """Valide et applique les champs. Faux si la saisie est refusée."""
        p = self.piece
        try:
            nom = self.txt_nom.text().strip()
            if not nom:
                raise ErreurSaisie("Nom de la pièce : champ vide.")
            largeur = lire_nombre(self.txt_largeur.text(), "Largeur")
            longueur = lire_nombre(self.txt_longueur.text(), "Longueur")
            plafond = lire_nombre(self.txt_hauteur.text(), "Hauteur sous plafond")
            valider_dimensions(largeur, longueur, plafond)
        except ErreurSaisie as exc:
            # On restaure d'abord les champs : l'ouverture de la boîte de dialogue
            # fait perdre le focus et redéclencherait la validation.
            self.rafraichir()
            self.erreur_saisie(exc)
            return False

        nouveau = (nom, largeur, longueur, plafond, self.c_niveau.currentData())
        if nouveau != (p.nom, p.largeur, p.longueur, p.hauteur_plafond, p.niveau):
            self.fenetre.enregistrer()
            p.nom, p.largeur, p.longueur, p.hauteur_plafond, p.niveau = nouveau
            self.fenetre.nom_piece_modifie()
            self.fenetre.piece_modifiee()
        self.rafraichir()  # normalise l'affichage ("4,5" -> "4.5")
        return True
