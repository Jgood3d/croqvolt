from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..domaine import (
    CALIBRES,
    SECTIONS,
    USAGES_CIRCUIT,
    ErreurSaisie,
    ReglageCircuit,
    bilan_circuits,
    cable_par_section,
    format_nombre,
    lire_nombre,
    remarques,
)

COLONNES = (
    "Circuit", "Usage", "Points", "Disjoncteur", "Section",
    "Dans les\npièces (m)", "Jusqu'au\ntableau (m)", "Total avec\nmarge (m)", "Pièces",
)
C_ID, C_USAGE, C_POINTS, C_CALIBRE, C_SECTION, C_LONGUEUR, C_LIAISON, C_TOTAL, C_PIECES = range(9)
LIAISON_MAX = 200.0  # m
FOND_ALERTE = QBrush(QColor("#fde7e5"))


class ListeChoix(QComboBox):
    """La molette fait défiler le tableau au lieu de changer la valeur survolée."""

    def wheelEvent(self, event):
        event.ignore()


class PanneauCircuits(QWidget):
    """Circuits de tout le logement : réglages modifiables, longueurs et alertes."""

    def __init__(self, fenetre):
        super().__init__()
        self.fenetre = fenetre
        self.bilans = []
        layout = QVBoxLayout(self)

        intro = QLabel(
            "Un même nom de circuit dans plusieurs pièces désigne un seul circuit. Une prise"
            " double compte pour deux points ; interrupteurs et arrivées ne comptent pas."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.table = QTableWidget(0, len(COLONNES))
        self.table.setHorizontalHeaderLabels(COLONNES)
        self.table.horizontalHeaderItem(C_LIAISON).setToolTip(
            "Du tableau au premier point, plus les trajets d'une pièce à l'autre.\n"
            "Calculé si le tableau est dans la même pièce que tout le circuit, sinon à saisir."
        )
        self.table.verticalHeader().hide()
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        entete = self.table.horizontalHeader()
        entete.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        for col, largeur in ((C_USAGE, 170), (C_LIAISON, 90)):  # sinon le total sort de l'écran
            entete.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            self.table.setColumnWidth(col, largeur)
        entete.setMinimumSectionSize(45)
        entete.setSectionResizeMode(C_PIECES, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, stretch=1)

        l_marge = QHBoxLayout()
        l_marge.addWidget(QLabel("Marge pour chutes et raccordements (%) :"))
        self.t_marge = QLineEdit()
        self.t_marge.setMaximumWidth(60)
        self.t_marge.editingFinished.connect(self.appliquer_marge)
        l_marge.addWidget(self.t_marge)
        l_marge.addStretch()
        layout.addLayout(l_marge)

        self.lbl_total = QLabel()
        self.lbl_alertes = QLabel()
        self.lbl_remarques = QLabel()
        self.lbl_alertes.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_remarques.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_total.setStyleSheet("font-weight: bold;")
        self.lbl_remarques.setStyleSheet("color: #c05000;")
        for lbl in (self.lbl_total, self.lbl_alertes, self.lbl_remarques):
            lbl.setWordWrap(True)
            layout.addWidget(lbl)

        avert = QLabel(
            "Contrôle indicatif du nombre de points, de la section et du calibre. Ne vérifie ni"
            " les puissances, ni les chutes de tension, ni les différentiels. À faire valider"
            " par un professionnel qualifié."
        )
        avert.setWordWrap(True)
        avert.setStyleSheet(
            "color: #7f3b00; background-color: #fff4e5; border: 1px solid #e0a050;"
            " padding: 4px; font-size: 11px;"
        )
        layout.addWidget(avert)

    # --- affichage ----------------------------------------------------
    def actualiser(self):
        """Met le tableau à jour ; les lignes ne sont recréées que si la liste des circuits
        change, pour ne pas perdre le champ en cours de saisie."""
        anciens = [b.id for b in self.bilans]
        self.bilans = bilan_circuits(self.fenetre.projet)
        if [b.id for b in self.bilans] != anciens:
            self._creer_lignes()
        for ligne, bilan in enumerate(self.bilans):
            self._remplir_ligne(ligne, bilan)
        self.t_marge.setText(format_nombre(self.fenetre.projet.marge_cable))

        totaux = cable_par_section(self.bilans)
        detail = "   ".join(
            f"{format_nombre(s)} mm² : ~ {format_nombre(round(m))} m" for s, m in totaux.items()
        )
        self.lbl_total.setText(f"Câble estimé, marge comprise :   {detail}" if totaux else
                               "Aucun circuit : donnez un circuit aux points de l'onglet Électricité.")
        alertes = [f"⚠ {b.id} : {a}" for b in self.bilans for a in b.alertes]
        if self.bilans:
            self.lbl_alertes.setText(
                "\n".join(alertes) or "Aucun dépassement détecté (ne vaut pas conformité)"
            )
        else:
            self.lbl_alertes.clear()
        self.lbl_alertes.setStyleSheet(
            f"color: {'red' if alertes else 'green'}; font-weight: bold;"
        )
        notes = remarques(self.fenetre.projet, self.bilans)
        self.lbl_remarques.setText("\n".join(notes))
        self.lbl_remarques.setVisible(bool(notes))

    @property
    def nb_alertes(self) -> int:
        return sum(len(b.alertes) for b in self.bilans)

    def _creer_lignes(self):
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.bilans))
        for ligne, bilan in enumerate(self.bilans):
            for col in (C_ID, C_POINTS, C_LONGUEUR, C_TOTAL, C_PIECES):
                item = QTableWidgetItem()
                if col not in (C_ID, C_PIECES):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(ligne, col, item)

            usage = ListeChoix()
            usage.addItem("", "")  # « Automatique », libellé dans _remplir_ligne
            for code, u in USAGES_CIRCUIT.items():
                usage.addItem(u.libelle, code)
            # La liste déroulée reste assez large pour les libellés entiers.
            usage.view().setMinimumWidth(usage.view().sizeHintForColumn(0) + 30)
            calibre = ListeChoix()
            for c in CALIBRES:
                calibre.addItem(f"{c} A", c)
            section = ListeChoix()
            for s in SECTIONS:
                section.addItem(f"{format_nombre(s)} mm²", s)
            liaison = QLineEdit()
            for col, champ in ((C_USAGE, usage), (C_CALIBRE, calibre), (C_SECTION, section)):
                champ.activated.connect(
                    lambda _, cid=bilan.id, col=col, champ=champ: self._choisir(cid, col, champ.currentData())
                )
                self.table.setCellWidget(ligne, col, champ)
            liaison.editingFinished.connect(
                lambda cid=bilan.id, champ=liaison: self._appliquer_liaison(cid, champ)
            )
            self.table.setCellWidget(ligne, C_LIAISON, liaison)

    def _remplir_ligne(self, ligne: int, b):
        reglage = self.fenetre.projet.circuits.get(b.id, ReglageCircuit())
        maxi = f" / {b.usage.points_max}" if b.usage.points_max is not None else ""
        for col, texte in (
            (C_ID, b.id),
            (C_POINTS, f"{b.nb_points}{maxi}"),
            (C_LONGUEUR, format_nombre(round(b.longueur_pieces, 1))),
            (C_TOTAL, ("" if b.liaison is not None else "≥ ") + format_nombre(round(b.longueur_totale, 1))),
            (C_PIECES, ", ".join(b.pieces)),
        ):
            item = self.table.item(ligne, col)
            item.setText(texte)
            item.setToolTip("\n".join(b.alertes) or texte)
            item.setBackground(FOND_ALERTE if b.alertes else QBrush())
        usage, calibre, section, liaison = (
            self.table.cellWidget(ligne, c) for c in (C_USAGE, C_CALIBRE, C_SECTION, C_LIAISON)
        )
        usage.setItemText(0, f"Auto : {b.usage_deduit.libelle}")
        usage.setCurrentIndex(usage.findData(reglage.usage))
        usage.setToolTip(usage.currentText())
        calibre.setCurrentIndex(calibre.findData(b.calibre))
        section.setCurrentIndex(section.findData(b.section))
        liaison.setText("" if reglage.liaison is None else format_nombre(reglage.liaison))
        liaison.setPlaceholderText(
            "à saisir" if b.liaison_calculee is None else f"auto : {format_nombre(round(b.liaison_calculee, 1))}"
        )

    # --- modifications ------------------------------------------------
    def _regler(self, cid: str, **valeurs):
        """Change des réglages d'un circuit (une étape d'historique), s'ils diffèrent."""
        actuel = self.fenetre.projet.circuits.get(cid, ReglageCircuit())
        if all(getattr(actuel, nom) == v for nom, v in valeurs.items()):
            return
        self.fenetre.enregistrer()
        reglage = self.fenetre.projet.circuits.setdefault(cid, ReglageCircuit())
        for nom, v in valeurs.items():
            setattr(reglage, nom, v)
        self.fenetre.circuits_modifies()

    def _choisir(self, cid: str, col: int, valeur):
        if col == C_USAGE:
            # Section et disjoncteur reprennent les valeurs du nouvel usage.
            self._regler(cid, usage=valeur, calibre=None, section=None)
            return
        usage = next(b.usage for b in self.bilans if b.id == cid)
        nom, defaut = ("calibre", usage.calibre) if col == C_CALIBRE else ("section", usage.section)
        self._regler(cid, **{nom: None if valeur == defaut else valeur})

    def _appliquer_liaison(self, cid: str, champ) -> bool:
        texte = champ.text().strip()
        try:
            valeur = lire_nombre(texte, "Longueur jusqu'au tableau") if texte else None
            if valeur is not None and not 0 <= valeur <= LIAISON_MAX:
                raise ErreurSaisie(f"Longueur jusqu'au tableau : entre 0 et {LIAISON_MAX:g} m.")
        except ErreurSaisie as exc:
            self.actualiser()  # restaure le champ avant la boîte de dialogue (perte de focus)
            QMessageBox.warning(self, "Saisie invalide", str(exc))
            return False
        self._regler(cid, liaison=valeur)
        return True

    def appliquer_marge(self) -> bool:
        try:
            marge = lire_nombre(self.t_marge.text(), "Marge")
            if not 0 <= marge <= 100:
                raise ErreurSaisie("Marge : entre 0 et 100 %.")
        except ErreurSaisie as exc:
            self.actualiser()
            QMessageBox.warning(self, "Saisie invalide", str(exc))
            return False
        if marge != self.fenetre.projet.marge_cable:
            self.fenetre.enregistrer()
            self.fenetre.projet.marge_cable = marge
            self.fenetre.circuits_modifies()
        return True

    def valider(self) -> bool:
        """Applique les champs en cours de frappe (voir FenetrePrincipale)."""
        return self.appliquer_marge() and all(
            self._appliquer_liaison(b.id, self.table.cellWidget(i, C_LIAISON))
            for i, b in enumerate(list(self.bilans))
        )
