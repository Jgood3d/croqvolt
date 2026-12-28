"""Scénario de la logique de l'interface avec de FAUX widgets (sans PyQt6).

Lancé en sous-processus par test_gui_logique.py : les faux modules PyQt6 ne
doivent pas polluer les autres tests. Vérifie les onglets, l'historique et la
validation ; ne vérifie PAS l'apparence ni les vrais signaux Qt.
"""
import os
import sys
import types
from unittest.mock import MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class W:
    """Widget générique : stocke un texte, une liste d'items et une ligne courante."""

    def __init__(self, *a, **k):
        self._t = a[0] if a and isinstance(a[0], str) else ""
        self._items, self._row, self._en = [], -1, True

    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return MagicMock()

    def setText(self, t): self._t = str(t)
    def text(self): return self._t
    def currentText(self): return self._t
    def addItems(self, items): self._items += items; self._t = self._t or items[0]
    def addItem(self, t): self._items.append(t)
    def clear(self): self._items = []
    def currentRow(self): return self._row
    def setCurrentRow(self, r): self._row = r
    def row(self, it): return max(self._row, 0)
    def item(self, r): return MagicMock()
    def currentItem(self): return MagicMock()
    def setEnabled(self, b): self._en = b
    def isChecked(self): return False
    def findText(self, t): return 0
    def setCurrentIndex(self, i): pass


class QSizePolicy(W):
    Policy = MagicMock()


msgs = []


class QMessageBox(W):
    class Icon:
        Warning = 1

    @staticmethod
    def warning(*a): msgs.append(a[2])

    information = critical = warning

    def exec(self): pass


def faux_module(nom, **attrs):
    m = types.ModuleType(nom)
    m.__dict__.update(attrs)
    sys.modules[nom] = m


noms = ("QApplication QCheckBox QComboBox QFileDialog QFormLayout QHBoxLayout QLabel "
        "QLineEdit QListWidget QMainWindow QPushButton QSplitter QTabWidget "
        "QVBoxLayout QWidget").split()
faux_module("PyQt6")
faux_module("PyQt6.QtCore",
            QSettings=lambda *a: MagicMock(value=lambda *a, **k: True, contains=lambda k: False),
            QTimer=MagicMock())
faux_module("PyQt6.QtGui", QAction=W)
faux_module("PyQt6.QtWidgets", QSizePolicy=QSizePolicy, QMessageBox=QMessageBox,
            **{n: W for n in noms})
faux_module("matplotlib.backends.backend_qtagg",
            FigureCanvasQTAgg=lambda fig: MagicMock(),
            NavigationToolbar2QT=lambda *a: MagicMock())

from plan_elec.gui.fenetre import FenetrePrincipale  # noqa: E402

f = FenetrePrincipale()
dim, ouv, elec, eau = f.onglets
assert f.btn_annuler._en is False  # rien à annuler au départ

# ajout valide (virgule décimale acceptée) + hauteur par défaut
elec.t_x.setText("2,5"); elec.t_y.setText("1"); elec.c_type.setText("prise_simple")
elec.c_mur.setText("Aucun (Libre X/Y)")
elec.ajouter()
assert f.piece_active.electricite[0].position == (2.5, 1.0), msgs
assert f.piece_active.electricite[0].hauteur == 0.3

# saisies refusées : rien n'est modifié, message explicite
elec.t_x.setText("99"); elec.ajouter()
assert len(f.piece_active.electricite) == 1 and "en dehors" in msgs[-1], msgs
elec.t_x.setText("1"); elec.t_haut.setText("9"); elec.ajouter()
assert len(f.piece_active.electricite) == 1 and "Hauteur" in msgs[-1]
elec.t_haut.setText("abc"); elec.ajouter()
assert "pas un nombre" in msgs[-1]

# dimensions : invalide -> champs restaurés ; valide avec virgule
dim.txt_largeur.setText("-3"); dim.appliquer()
assert dim.txt_largeur.text() == "5.0" and f.piece_active.largeur == 5.0
dim.txt_largeur.setText("6,5"); dim.appliquer()
assert f.piece_active.largeur == 6.5 and dim.txt_largeur.text() == "6.5"

# annuler / rétablir
assert f.historique.peut_annuler
f.annuler(); assert f.piece_active.largeur == 5.0
f.annuler(); assert len(f.piece_active.electricite) == 0
f.retablir(); f.retablir()
assert f.piece_active.largeur == 6.5 and len(f.piece_active.electricite) == 1

# ouverture trop grande refusée
ouv.t_pos.setText("5"); ouv.t_larg.setText("3"); ouv.c_mur.setText("nord"); ouv.ajouter()
assert not f.piece_active.ouvertures and "dépasse" in msgs[-1]

# point d'eau, nouvelle pièce puis annulation
eau.t_x.setText("1"); eau.t_y.setText("1"); eau.ajouter()
assert len(f.piece_active.eau) == 1
f.ajouter_nouvelle_piece()
assert len(f.projet.pieces) == 2 and f.piece_active is f.projet.pieces[1]
f.annuler()
assert len(f.projet.pieces) == 1 and f.piece_active is f.projet.pieces[0]

# réduction de la pièce : incohérences détectées, sans plantage
dim.txt_largeur.setText("1"); dim.appliquer()
from plan_elec.domaine import verifier_coherence  # noqa: E402
assert verifier_coherence(f.piece_active)
print("SCENARIO OK")
