"""Base commune des plans interactifs : canvas Matplotlib, zoom, marges et aperçu."""

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

COULEUR = "#0078d4"  # sélection et aperçus


class Toile(QWidget):
    """La sous-classe définit `actualiser()`, qui redessine tout. Un aperçu se dessine
    par-dessus l'image du plan, sans redessiner celui-ci."""

    MARGE_DROITE = 0.2  # pouces

    def __init__(self):
        super().__init__()
        self.disposition = QVBoxLayout(self)
        self.figure = Figure(dpi=100)  # la valeur par défaut varie selon la version de Matplotlib
        self.ax = self.figure.add_subplot(111)
        self.ax.format_coord = lambda x, y: f"X {x:.2f} m   Y {y:.2f} m"
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._fond = None
        # Les textes sont placés selon la taille du plan : redessin une fois celle-ci stable.
        self._minuteur = QTimer(self, singleShot=True, interval=150)
        self._minuteur.timeout.connect(self.actualiser)
        self.canvas.mpl_connect("scroll_event", self.zoom_molette)
        self.canvas.mpl_connect("resize_event", self.taille_modifiee)
        self.canvas.mpl_connect("draw_event", self._memoriser_fond)

        self.toolbar = NavigationToolbar(self.canvas, self)
        self.disposition.addWidget(self.toolbar)
        self.disposition.addWidget(self.canvas, stretch=1)

    def actualiser(self, *_):
        raise NotImplementedError

    def zoom_molette(self, event):
        if event.inaxes != self.ax:
            return
        if self.toolbar._nav_stack() is None:
            self.toolbar.push_current()  # la vue d'origine, pour le bouton « maison »
        facteur = 0.85 if event.button == "up" else 1.15
        xdata, ydata = event.xdata, event.ydata
        xmin, xmax = self.ax.get_xlim()
        ymin, ymax = self.ax.get_ylim()
        self.ax.set_xlim(xdata - (xdata - xmin) * facteur, xdata + (xmax - xdata) * facteur)
        self.ax.set_ylim(ydata - (ydata - ymin) * facteur, ydata + (ymax - ydata) * facteur)
        self.canvas.draw_idle()

    def taille_modifiee(self, _event=None):
        """Marges fixes en pouces : les titres des axes restent entiers à toute taille."""
        l, h = self.figure.get_size_inches()
        self.figure.subplots_adjust(
            left=min(0.75 / l, 0.4), right=1 - min(self.MARGE_DROITE / l, 0.3),
            bottom=min(0.65 / h, 0.4), top=1 - min(0.4 / h, 0.2),
        )
        self._minuteur.start()

    # --- souris -------------------------------------------------------
    def pixels(self, n: float) -> float:
        """Pixels logiques convertis en pixels de l'image."""
        return n * self.canvas.device_pixel_ratio

    def metres(self, event):
        # Calculé même hors du plan (event.xdata y vaut None).
        return self.ax.transData.inverted().transform((event.x, event.y))

    # --- aperçu -------------------------------------------------------
    def _memoriser_fond(self, _event):
        self._fond = self.canvas.copy_from_bbox(self.figure.bbox)

    def montrer_apercu(self, creer_artistes=None):
        """Remet l'image du plan, puis dessine les objets que `creer_artistes(ax)` ajoute
        à l'axe et renvoie ; ils en sont aussitôt retirés."""
        if self._fond is None:
            return
        self.canvas.restore_region(self._fond)
        for artiste in creer_artistes(self.ax) if creer_artistes else ():
            self.ax.draw_artist(artiste)
            artiste.remove()
        self.canvas.blit(self.figure.bbox)
