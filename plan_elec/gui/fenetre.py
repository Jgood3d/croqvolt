import copy
import sys
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtGui import QAction, QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QMainWindow, QMessageBox, QPushButton, QSplitter, QTabWidget, QVBoxLayout, QWidget,
)

from ..avertissement import TEXTE_LONG, TITRE
from ..domaine import (
    Historique,
    Piece,
    ProjetLogement,
    deplacer_piece,
    dupliquer_piece,
    nouvelle_piece,
)
from ..version import VERSION
from . import actions
from .onglet_dimensions import OngletDimensions
from .onglet_eau import OngletEau
from .onglet_electricite import OngletElectricite
from .onglet_ouvertures import OngletOuvertures
from .panneau_circuits import PanneauCircuits
from .panneau_ensemble import PanneauEnsemble
from .panneau_plan import PanneauPlan
from .soutien import BoutonCafe, ouvrir_page_kofi

ICONE = Path(__file__).resolve().parent.parent / "ressources" / "croqvolt.png"
NOM_APPLICATION = f"Croq'Volt {VERSION} : aide au plan électrique (réf. NF C 15-100)"


def projet_vierge() -> ProjetLogement:
    return ProjetLogement(pieces=[Piece("Salon", 5.0, 4.0)])


class FenetrePrincipale(QMainWindow):
    """Fenêtre principale : liste des pièces | onglets de saisie | plan.

    État : `projet`, `piece_active` (référence vers l'une de ses pièces) et
    `chemin_projet` (fichier d'enregistrement, None si jamais enregistré).
    Les onglets modifient le modèle après validation, en passant par
    `enregistrer()` (historique) puis `piece_modifiee()` (redessin).
    """

    def __init__(self, settings=None):
        super().__init__()
        self.setGeometry(50, 50, 1400, 850)

        self.settings = settings or QSettings("CroqVolt", "CroqVolt")
        self.historique = Historique()

        self.init_ui()
        self.creer_menus()
        self.installer_projet(projet_vierge(), None)
        self.restaurer_agencement()
        QTimer.singleShot(0, lambda: self.afficher_avertissement(demarrage=True))

    # --- construction -------------------------------------------------
    def init_ui(self):
        widget_central = QWidget()
        self.setCentralWidget(widget_central)
        main_layout = QHBoxLayout(widget_central)
        self.splitter = QSplitter()

        self.splitter.addWidget(self._creer_panneau_pieces())

        self.tabs = tabs = QTabWidget()
        self.onglets = [
            OngletDimensions(self),
            OngletOuvertures(self),
            OngletElectricite(self),
            OngletEau(self),
        ]
        for onglet in self.onglets:
            tabs.addTab(onglet, onglet.TITRE)
        self.onglets_elements = self.onglets[1:]
        tabs.currentChanged.connect(self.quitter_placement)
        self.splitter.addWidget(tabs)

        self.panneau_plan = PanneauPlan(self)
        self.panneau_circuits = PanneauCircuits(self)
        self.vues = QTabWidget()
        self.vues.addTab(self.panneau_plan, "Plan de la pièce")
        self.panneau_ensemble = PanneauEnsemble(self)
        self.vues.addTab(self.panneau_ensemble, "Plan d'ensemble")
        self.vues.addTab(self.panneau_circuits, "Circuits du logement")
        self.vues.currentChanged.connect(self.panneau_ensemble.actualiser)
        self.splitter.addWidget(self.vues)

        main_layout.addWidget(self.splitter)
        self.statusBar()  # créée dès le départ : son apparition décalerait le plan
        QShortcut(QKeySequence("Esc"), self, activated=self.echap)

    def _creer_panneau_pieces(self):
        panneau = QWidget()
        layout = QVBoxLayout(panneau)
        layout.addWidget(QLabel("<b>Nom du projet</b>"))
        self.txt_projet = QLineEdit()
        self.txt_projet.editingFinished.connect(self.appliquer_nom_projet)
        layout.addWidget(self.txt_projet)

        layout.addWidget(QLabel("<b>Pièces du Logement</b>"))

        self.list_pieces = QListWidget()
        self.list_pieces.currentRowChanged.connect(self.changer_piece_active)
        layout.addWidget(self.list_pieces)

        btn_add = QPushButton("➕ Ajouter une Pièce")
        btn_add.clicked.connect(self.ajouter_nouvelle_piece)
        layout.addWidget(btn_add)

        l_pieces = QHBoxLayout()
        self.btn_dupliquer = QPushButton("Dupliquer")
        self.btn_dupliquer.clicked.connect(self.dupliquer_piece_active)
        self.btn_supprimer = QPushButton("Supprimer")
        self.btn_supprimer.clicked.connect(self.supprimer_piece_active)
        l_pieces.addWidget(self.btn_dupliquer)
        l_pieces.addWidget(self.btn_supprimer)
        layout.addLayout(l_pieces)

        l_ordre = QHBoxLayout()
        self.btn_monter = QPushButton("▲ Monter")
        self.btn_monter.clicked.connect(lambda: self.deplacer_piece_active(-1))
        self.btn_descendre = QPushButton("▼ Descendre")
        self.btn_descendre.clicked.connect(lambda: self.deplacer_piece_active(1))
        l_ordre.addWidget(self.btn_monter)
        l_ordre.addWidget(self.btn_descendre)
        layout.addLayout(l_ordre)

        l_hist = QHBoxLayout()
        self.btn_annuler = QPushButton("↩ Annuler")
        self.btn_annuler.clicked.connect(self.annuler)
        self.btn_retablir = QPushButton("↪ Rétablir")
        self.btn_retablir.clicked.connect(self.retablir)
        l_hist.addWidget(self.btn_annuler)
        l_hist.addWidget(self.btn_retablir)
        layout.addLayout(l_hist)
        return panneau

    def creer_menus(self):
        menu_fichier = self.menuBar().addMenu("&Fichier")
        for entree in (
            ("Nouveau", "Ctrl+N", actions.nouveau_projet),
            ("Ouvrir…", "Ctrl+O", actions.ouvrir_projet),
            None,
            ("Enregistrer", "Ctrl+S", actions.enregistrer_projet),
            ("Enregistrer sous…", "Ctrl+Shift+S", actions.enregistrer_projet_sous),
            None,
            ("Exporter le dossier PDF…", "Ctrl+E", actions.generer_pdf),
            ("Exporter la pièce en DXF…", "", actions.exporter_dxf),
            ("Exporter le logement en DXF…", "", actions.exporter_dxf_logement),
            None,
            ("Quitter", "Ctrl+Q", lambda fenetre: fenetre.close()),
        ):
            if entree is None:
                menu_fichier.addSeparator()
                continue
            titre, raccourci, fonction = entree
            act = QAction(titre, self)
            if raccourci:
                act.setShortcut(raccourci)
            act.triggered.connect(lambda _=False, fonction=fonction: fonction(self))
            menu_fichier.addAction(act)

        menu_edition = self.menuBar().addMenu("&Édition")
        self.act_annuler = QAction("Annuler", self)
        self.act_annuler.setShortcut("Ctrl+Z")
        self.act_annuler.triggered.connect(self.annuler)
        self.act_retablir = QAction("Rétablir", self)
        self.act_retablir.setShortcuts(["Ctrl+Y", "Ctrl+Shift+Z"])
        self.act_retablir.triggered.connect(self.retablir)
        menu_edition.addAction(self.act_annuler)
        menu_edition.addAction(self.act_retablir)

        menu_aide = self.menuBar().addMenu("&Aide")
        act_avert = QAction("Avertissement…", self)
        act_avert.triggered.connect(lambda: self.afficher_avertissement())
        menu_aide.addAction(act_avert)
        self.act_soutien = QAction("Soutenir le projet : offrir un café…", self)
        self.act_soutien.triggered.connect(lambda: ouvrir_page_kofi())
        menu_aide.addAction(self.act_soutien)

        self.menuBar().setCornerWidget(BoutonCafe(), Qt.Corner.TopRightCorner)

    # --- préférences --------------------------------------------------
    def closeEvent(self, event):
        if not actions.confirmer_abandon(self):
            event.ignore()
            return
        self.settings.setValue("splitterSizes", self.splitter.saveState())
        self.settings.setValue("windowGeometry", self.saveGeometry())
        super().closeEvent(event)

    def restaurer_agencement(self):
        if self.settings.contains("splitterSizes"):
            self.splitter.restoreState(self.settings.value("splitterSizes"))
        if self.settings.contains("windowGeometry"):
            self.restoreGeometry(self.settings.value("windowGeometry"))

    def afficher_avertissement(self, demarrage: bool = False):
        """Affiche l'avertissement. Au démarrage, il peut être masqué par l'utilisateur
        (le rappel permanent dans la fenêtre et les exports restent)."""
        if demarrage and self.settings.value("avertissement_masque", False, type=bool):
            return
        boite = QMessageBox(QMessageBox.Icon.Warning, TITRE, TEXTE_LONG, parent=self)
        case = None
        if demarrage:
            case = QCheckBox("Ne plus afficher au démarrage")
            boite.setCheckBox(case)
        boite.exec()
        if case is not None and case.isChecked():
            self.settings.setValue("avertissement_masque", True)

    # --- contrat avec les onglets ------------------------------------
    def enregistrer(self):
        """À appeler juste avant toute modification du modèle."""
        self.historique.enregistrer(self._etat())
        self.maj_boutons_historique()

    def piece_modifiee(self):
        self.panneau_plan.actualiser()
        self.circuits_modifies()

    def circuits_modifies(self):
        """Recalcule ce qui porte sur tout le logement : circuits et plan d'ensemble."""
        self.panneau_circuits.actualiser()
        self.panneau_ensemble.actualiser()
        n = self.panneau_circuits.nb_alertes
        self.vues.setTabText(
            self.vues.indexOf(self.panneau_circuits), "Circuits du logement" + (f" (⚠ {n})" if n else "")
        )
        self.maj_titre()

    def nom_piece_modifie(self):
        self.list_pieces.item(self.index_actif()).setText(self.piece_active.nom)

    def actualiser_formulaires_piece_active(self):
        for onglet in self.onglets:
            onglet.rafraichir()

    # --- souris (voir souris.py) ---------------------------------------
    def onglets_par_priorite(self):
        """Groupes d'onglets à chercher sous le curseur : les points avant les ouvertures."""
        ouvertures, electricite, eau = self.onglets_elements
        return (electricite, eau), (ouvertures,)

    def onglet_de_placement(self):
        """Onglet dont le mode « Placer sur le plan » est actif, ou None."""
        return next((o for o in self.onglets_elements if o.btn_placer.isChecked()), None)

    def mode_placement_change(self, actif: bool):
        if actif:
            self.vues.setCurrentWidget(self.panneau_plan)
            self.panneau_plan.selectionner(None)
            self.statusBar().showMessage(
                "Cliquez sur le plan pour ajouter. Maj : placement libre. Échap : terminer."
            )
        else:
            self.statusBar().clearMessage()
            self.panneau_plan.souris.abandonner()

    def quitter_placement(self, *_):
        for onglet in self.onglets_elements:
            onglet.btn_placer.setChecked(False)

    def echap(self):
        if not (self.panneau_ensemble.abandonner() or self.panneau_plan.souris.abandonner()):
            self.quitter_placement()

    def montrer_selection(self, element):
        for onglet in self.onglets_elements:
            onglet.montrer(element)
            if onglet.liste.currentRow() >= 0:
                self.tabs.setCurrentWidget(onglet)

    def ouvrir_plan_de(self, piece):
        self.list_pieces.setCurrentRow(next(i for i, p in enumerate(self.projet.pieces) if p is piece))
        self.vues.setCurrentWidget(self.panneau_plan)

    # --- projet -------------------------------------------------------
    def installer_projet(self, projet, chemin):
        """Remplace le projet (nouveau, ouverture). L'historique repart de zéro : annuler ne
        doit pas ramener un ancien projet que Ctrl+S écrirait dans le fichier du nouveau."""
        self.historique.vider()
        self.projet = projet
        self.marquer_enregistre(chemin)
        self.appliquer_etat((projet, 0))

    def marquer_enregistre(self, chemin):
        self.chemin_projet = chemin
        self._projet_enregistre = copy.deepcopy(self.projet)
        self.maj_titre()

    @property
    def est_modifie(self) -> bool:
        return self.projet != self._projet_enregistre

    def maj_titre(self):
        self.setWindowTitle(f"{self.projet.nom}[*] - {NOM_APPLICATION}")
        self.setWindowModified(self.est_modifie)

    def appliquer_nom_projet(self):
        nom = self.txt_projet.text().strip()
        if nom and nom != self.projet.nom:
            self.enregistrer()
            self.projet.nom = nom
            self.maj_titre()
        self.txt_projet.setText(self.projet.nom)

    def valider_saisie_en_cours(self) -> bool:
        """Prend en compte un champ encore en cours de frappe (un raccourci comme Ctrl+S
        ne le fait pas quitter). Faux si la saisie est refusée."""
        self.appliquer_nom_projet()
        return self.onglets[0].appliquer() and self.panneau_circuits.valider() and (
            self.panneau_ensemble.appliquer_etage()
        )

    # --- historique ---------------------------------------------------
    def _etat(self):
        return (self.projet, self.index_actif())

    def maj_boutons_historique(self):
        for w in (self.act_annuler, self.btn_annuler):
            w.setEnabled(self.historique.peut_annuler)
        for w in (self.act_retablir, self.btn_retablir):
            w.setEnabled(self.historique.peut_retablir)

    def appliquer_etat(self, etat):
        self.projet, idx = etat
        idx = min(idx, len(self.projet.pieces) - 1)
        self.piece_active = self.projet.pieces[idx]
        self.panneau_plan.selection = None
        self.txt_projet.setText(self.projet.nom)
        self.rafraichir_liste_pieces()
        self.actualiser_formulaires_piece_active()
        self.panneau_plan.actualiser()
        self.maj_boutons_historique()
        self.circuits_modifies()

    def annuler(self):
        etat = self.historique.annuler(self._etat())
        if etat is not None:
            self.appliquer_etat(etat)

    def retablir(self):
        etat = self.historique.retablir(self._etat())
        if etat is not None:
            self.appliquer_etat(etat)

    # --- pièces -------------------------------------------------------
    def index_actif(self) -> int:
        # Comparaison par identité : deux pièces peuvent être égales.
        return next(i for i, p in enumerate(self.projet.pieces) if p is self.piece_active)

    def rafraichir_liste_pieces(self):
        self.list_pieces.blockSignals(True)  # remplir la liste ne change pas la pièce active
        self.list_pieces.clear()
        self.list_pieces.addItems([p.nom for p in self.projet.pieces])
        self.list_pieces.setCurrentRow(self.index_actif())
        self.list_pieces.blockSignals(False)
        self.maj_boutons_pieces()

    def maj_boutons_pieces(self):
        idx, dernier = self.index_actif(), len(self.projet.pieces) - 1
        self.btn_supprimer.setEnabled(dernier > 0)  # un projet garde au moins une pièce
        self.btn_monter.setEnabled(idx > 0)
        self.btn_descendre.setEnabled(idx < dernier)

    def changer_piece_active(self, idx):
        """Clic ou flèches du clavier dans la liste."""
        if 0 <= idx < len(self.projet.pieces):
            self.piece_active = self.projet.pieces[idx]
            self.panneau_plan.selection = None
            self.maj_boutons_pieces()
            self.actualiser_formulaires_piece_active()
            self.panneau_plan.actualiser()
            self.panneau_ensemble.actualiser()  # pièce active entourée

    def ajouter_nouvelle_piece(self):
        self.enregistrer()
        self.projet.pieces.append(nouvelle_piece(self.projet))
        self.appliquer_etat((self.projet, len(self.projet.pieces) - 1))

    def dupliquer_piece_active(self):
        self.enregistrer()
        self.appliquer_etat((self.projet, dupliquer_piece(self.projet, self.index_actif())))

    def supprimer_piece_active(self):
        if len(self.projet.pieces) < 2:
            return
        self.enregistrer()
        idx, nom = self.index_actif(), self.piece_active.nom
        self.projet.pieces.pop(idx)
        self.appliquer_etat((self.projet, idx))
        self.statusBar().showMessage(f"« {nom} » supprimée. Ctrl+Z pour la récupérer.", 8000)

    def deplacer_piece_active(self, decalage: int):
        self.enregistrer()
        self.appliquer_etat((self.projet, deplacer_piece(self.projet, self.index_actif(), decalage)))


def lancer():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICONE)))
    if sys.argv[1:2] == ["--verifier"]:  # logiciel compilé, voir verification.py
        from ..verification import verifier

        sys.exit(verifier(sys.argv[2]))
    fenetre = FenetrePrincipale()
    fenetre.show()
    sys.exit(app.exec())
