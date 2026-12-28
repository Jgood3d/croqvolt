from PyQt6.QtWidgets import (
    QComboBox, QFormLayout, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton,
    QVBoxLayout,
)

from ..domaine import (
    CATALOGUE_ELEC,
    MURS,
    PROVENANCES,
    ErreurSaisie,
    PointElectrique,
    libelle,
    lire_nombre,
    longueur_mur,
    point_sur_mur,
    valider_hauteur,
    valider_position,
)
from .onglet_base import OngletElements

# Libellés remplacés quand le type change ; un texte tapé par l'utilisateur est conservé.
LIBELLES_PROPOSES = {"", "Prise"} | {t.libelle for t in CATALOGUE_ELEC.values()}


class OngletElectricite(OngletElements):
    TITRE = "Électricité"
    COLLECTION = "electricite"

    def __init__(self, fenetre):
        super().__init__(fenetre)
        layout = QVBoxLayout(self)
        self.form = form = QFormLayout()

        self.c_type = QComboBox()
        for code, type_ in CATALOGUE_ELEC.items():
            self.c_type.addItem(type_.libelle, code)
        self.c_mur = QComboBox()
        self.c_mur.addItem("Libre (X / Y)", None)
        for mur in ("sud", "nord", "ouest", "est"):
            self.c_mur.addItem(f"Sur le mur {mur}", mur)
        self.c_mur.currentIndexChanged.connect(self.adapter_formulaire)
        self.t_dist_mur = QLineEdit("1.0")
        self.t_x = QLineEdit("2.0")
        self.t_y = QLineEdit("2.0")
        self.t_haut = QLineEdit(str(CATALOGUE_ELEC["prise_simple"].hauteur))
        self.c_type.currentIndexChanged.connect(self.type_change)
        self.t_label = QLineEdit(CATALOGUE_ELEC["prise_simple"].libelle)
        self.t_circuit = QLineEdit("C1")
        self.c_prov = QComboBox()
        self.c_prov.addItems(list(PROVENANCES))

        btn_ajout = QPushButton("➕ Ajouter à cette position")
        btn_ajout.clicked.connect(self.ajouter)
        self.btn_modif = QPushButton("✏️ Enregistrer Modifications")
        self.btn_modif.clicked.connect(self.modifier)

        form.addRow("Type :", self.c_type)
        form.addRow("Libellé :", self.t_label)
        form.addRow("Circuit (ex : C1) :", self.t_circuit)
        form.addRow("Hauteur de pose (m) :", self.t_haut)
        form.addRow("Source :", self.c_prov)
        form.addRow(self.creer_bouton_placer())
        form.addRow("Position :", self.c_mur)
        form.addRow("Distance du coin (m) :", self.t_dist_mur)
        form.addRow("X (m) :", self.t_x)
        form.addRow("Y (m) :", self.t_y)
        form.addRow(btn_ajout)
        form.addRow(self.btn_modif)
        layout.addLayout(form)

        self.liste = QListWidget()
        self.liste.itemClicked.connect(self.clic_liste)
        self.liste.currentRowChanged.connect(lambda row: self.btn_modif.setEnabled(row >= 0))
        layout.addWidget(QLabel("Appareillages dans la pièce (Cliquer pour éditer) :"))
        layout.addWidget(self.liste)

        btn_suppr = QPushButton("🗑 Supprimer Sélection")
        btn_suppr.clicked.connect(self.supprimer)
        layout.addWidget(btn_suppr)
        self.btn_modif.setEnabled(False)
        self.adapter_formulaire()

    # --- formulaire ---------------------------------------------------
    def type_change(self, *_):
        """Propose la hauteur de pose usuelle et le libellé du type choisi (modifiables)."""
        type_ = CATALOGUE_ELEC[self.c_type.currentData()]
        self.t_haut.setText(str(type_.hauteur))
        if self.t_label.text().strip() in LIBELLES_PROPOSES:
            self.t_label.setText(type_.libelle)
        self.adapter_formulaire()

    def adapter_formulaire(self, *_):
        """N'affiche que les champs utiles au type et au mode de position choisis."""
        sur_mur = self.c_mur.currentData() is not None
        self.form.setRowVisible(self.t_dist_mur, sur_mur)
        self.form.setRowVisible(self.t_x, not sur_mur)
        self.form.setRowVisible(self.t_y, not sur_mur)
        self.form.setRowVisible(self.c_prov, self.c_type.currentData() == "arrivee_alim")

    def montrer(self, element):
        super().montrer(element)
        if self.liste.currentRow() >= 0:
            self.charger_dans_formulaire(element)

    def charger_dans_formulaire(self, e):
        idx_type = self.c_type.findData(e.type)
        if idx_type >= 0:
            self.c_type.setCurrentIndex(idx_type)

        self.c_mur.setCurrentIndex(0)
        self.t_x.setText(str(e.position[0]))
        self.t_y.setText(str(e.position[1]))
        self.t_haut.setText(str(e.hauteur))  # après le type (qui propose un défaut)
        self.t_label.setText(e.label)
        self.t_circuit.setText(e.circuit_id)
        if e.provenance:
            idx_p = self.c_prov.findText(e.provenance)
            if idx_p >= 0:
                self.c_prov.setCurrentIndex(idx_p)

    def calculer_coords(self):
        mur = self.c_mur.currentData()
        p = self.piece
        l, h = p.largeur, p.longueur

        if mur in MURS:
            dist = lire_nombre(self.t_dist_mur.text(), "Distance du coin")
            lm = longueur_mur(mur, l, h)
            if not 0 <= dist <= lm:
                raise ErreurSaisie(
                    f"Distance du coin : {dist:g} m hors du mur {mur} (0 à {lm:g} m)."
                )
            return point_sur_mur(p, mur, dist)
        return (
            lire_nombre(self.t_x.text(), "Pos X"),
            lire_nombre(self.t_y.text(), "Pos Y"),
        )

    def lire_formulaire(self, position=None):
        """Champs validés du formulaire, prêts pour PointElectrique. Lève ErreurSaisie.

        `position` : emplacement choisi à la souris, sinon celui du formulaire."""
        p = self.piece
        x, y = position or self.calculer_coords()
        valider_position(x, y, p.largeur, p.longueur, "Appareillage")
        haut = lire_nombre(self.t_haut.text(), "Hauteur de pose")
        valider_hauteur(haut, p.hauteur_plafond)
        type_ = self.c_type.currentData()
        est_arrivee = type_ == "arrivee_alim"
        return dict(
            type=type_,
            position=(round(x, 2), round(y, 2)),
            label=self.t_label.text(),
            hauteur=haut,
            circuit_id=self.t_circuit.text().strip(),
            est_arrivee=est_arrivee,
            provenance=self.c_prov.currentText() if est_arrivee else "",
        )

    # --- actions ------------------------------------------------------
    def creer(self, cible):
        return PointElectrique(**self.lire_formulaire(cible.valeur))

    def ajouter(self):
        try:
            element = PointElectrique(**self.lire_formulaire())
        except ErreurSaisie as exc:
            self.erreur_saisie(exc)
            return
        self.ajouter_element(element)

    def modifier(self):
        row = self.liste.currentRow()
        if row < 0:
            QMessageBox.warning(
                self,
                "Sélection",
                "Veuillez sélectionner un élément dans la liste à modifier.",
            )
            return
        try:
            champs = self.lire_formulaire()
        except ErreurSaisie as exc:
            self.erreur_saisie(exc)
            return
        self.fenetre.enregistrer()
        pt = self.piece.electricite[row]
        for nom, valeur in champs.items():
            setattr(pt, nom, valeur)
        self.rafraichir()
        self.fenetre.piece_modifiee()
        self.fenetre.panneau_plan.selectionner(pt)

    def rafraichir(self):
        self.liste.clear()
        for e in self.piece.electricite:
            info_c = f" [Circ: {e.circuit_id}]" if e.circuit_id else ""
            info_p = f" ⚡({e.provenance})" if e.provenance else ""
            self.liste.addItem(
                f"{libelle(e.type)} ({e.position[0]}, {e.position[1]}) h={e.hauteur:g} m :"
                f" {e.label}{info_c}{info_p}"
            )
