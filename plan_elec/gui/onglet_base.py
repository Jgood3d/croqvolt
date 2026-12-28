from dataclasses import dataclass
from typing import Any, Tuple

from PyQt6.QtWidgets import QMessageBox, QPushButton, QWidget

from ..domaine import ErreurSaisie, placer_point


@dataclass
class Cible:
    """Emplacement visé à la souris."""

    valeur: Any  # (x, y) pour un point, (mur, position) pour une ouverture
    segment: Tuple  # aperçu : ((x0, y0), (x1, y1)) en mètres
    texte: str


class OngletBase(QWidget):
    """Onglet de saisie lié à la fenêtre principale.

    Contrat avec `FenetrePrincipale` :
    - `fenetre.piece_active` : pièce éditée ;
    - `fenetre.enregistrer()` : à appeler juste avant toute modification (annuler) ;
    - `fenetre.piece_modifiee()` : à appeler après (redessine, met à jour le statut) ;
    - `rafraichir()` : recharge formulaires et listes depuis la pièce active.
    """

    TITRE = ""

    def __init__(self, fenetre):
        super().__init__()
        self.fenetre = fenetre

    @property
    def piece(self):
        return self.fenetre.piece_active

    def rafraichir(self) -> None:
        raise NotImplementedError

    def erreur_saisie(self, exc) -> None:
        QMessageBox.warning(self, "Saisie invalide", str(exc))


class OngletElements(OngletBase):
    """Onglet gérant une liste d'éléments de la pièce, aussi manipulables à la souris.

    La sous-classe crée `self.liste` et définit `creer(cible)`. Les méthodes de géométrie
    conviennent aux points (attribut `position` = (x, y)) ; les ouvertures les redéfinissent.
    """

    COLLECTION = ""  # attribut de Piece
    ACCROCHE_MURS = True

    def creer_bouton_placer(self) -> QPushButton:
        self.btn_placer = QPushButton("🖱 Placer sur le plan")
        self.btn_placer.setCheckable(True)
        self.btn_placer.setToolTip(
            "Chaque clic sur le plan ajoute un élément avec les réglages ci-dessus.\n"
            "Maj : sans accroche ni arrondi à 5 cm. Échap : terminer."
        )
        self.btn_placer.toggled.connect(self.fenetre.mode_placement_change)
        return self.btn_placer

    # --- liste et sélection -------------------------------------------
    def elements(self) -> list:
        return getattr(self.piece, self.COLLECTION)

    def montrer(self, element) -> None:
        """Sélectionne la ligne de `element` (aucune s'il n'est pas dans cet onglet)."""
        row = next((i for i, e in enumerate(self.elements()) if e is element), -1)
        self.liste.setCurrentRow(row)

    def clic_liste(self, item) -> None:
        self.fenetre.panneau_plan.selectionner(self.elements()[self.liste.row(item)])

    def supprimer(self) -> None:
        row = self.liste.currentRow()
        if row >= 0:
            self.fenetre.enregistrer()
            self.elements().pop(row)
            self.rafraichir()
            self.fenetre.piece_modifiee()

    # --- géométrie ----------------------------------------------------
    def ancre(self, element):
        return element.position

    def segment(self, element):
        return element.position, element.position

    def viser(self, x: float, y: float, libre: bool, element=None):
        """Emplacement retenu pour un point visé en (x, y), ou None."""
        px, py = placer_point(self.piece, x, y, self.ACCROCHE_MURS, libre)
        return Cible((px, py), ((px, py), (px, py)), f"X {px:.2f} m   Y {py:.2f} m")

    # --- souris -------------------------------------------------------
    def creer(self, cible: Cible):
        """Nouvel élément selon le formulaire ; lève ErreurSaisie."""
        raise NotImplementedError

    def appliquer_cible(self, element, valeur) -> None:
        element.position = valeur

    def valeur_actuelle(self, element):
        return element.position

    def placer(self, x: float, y: float, libre: bool) -> None:
        try:
            cible = self.viser(x, y, libre)
            if cible is None:
                raise ErreurSaisie("Cet élément ne tient sur aucun mur de la pièce.")
            element = self.creer(cible)
        except ErreurSaisie as exc:
            self.btn_placer.setChecked(False)
            self.erreur_saisie(exc)
            return
        self.ajouter_element(element)

    def ajouter_element(self, element) -> None:
        self.fenetre.enregistrer()
        self.elements().append(element)
        self.rafraichir()
        self.fenetre.piece_modifiee()

    def deplacer(self, element, cible) -> bool:
        """Vrai si l'élément a changé de place."""
        if cible is None or cible.valeur == self.valeur_actuelle(element):
            return False
        self.fenetre.enregistrer()
        self.appliquer_cible(element, cible.valeur)
        self.rafraichir()
        self.fenetre.piece_modifiee()
        return True
