"""Soutien au projet : page Ko-fi et bouton « Buy me a coffee » (les mêmes que Laser Studio Pro)."""

from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import QPushButton

URL_KOFI = "https://ko-fi.com/jb3dlaser"
IMAGE = Path(__file__).resolve().parent.parent / "ressources" / "buy_me_a_coffee.png"


def ouvrir_page_kofi():
    """Ouvre la page Ko-fi dans le navigateur."""
    QDesktopServices.openUrl(QUrl(URL_KOFI))


class BoutonCafe(QPushButton):
    """Bouton rond et plat avec le logo ; affiche « ☕ » si l'image manque."""

    def __init__(self, taille_icone=24, parent=None):
        super().__init__(parent)
        taille = taille_icone + 4
        self.setFlat(True)
        self.setFixedSize(taille, taille)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # ne prend pas le focus d'un champ en cours de saisie
        self.setToolTip("Soutenir le projet : offrir un café (ouvre Ko-fi dans le navigateur)")
        self.setAccessibleName("Offrir un café")
        self.setStyleSheet(
            f"QPushButton {{ border: none; border-radius: {taille // 2}px; background-color: transparent; }}"
            "QPushButton:hover { background-color: rgba(255, 221, 0, 45); }"
        )
        if IMAGE.is_file():
            self.setIcon(QIcon(str(IMAGE)))
            self.setIconSize(QSize(taille_icone, taille_icone))
        else:
            self.setText("☕")
        self.clicked.connect(lambda: ouvrir_page_kofi())
