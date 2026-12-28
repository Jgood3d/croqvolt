import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Les tests de l'interface utilisent de vrais widgets, sans afficher de fenêtre.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
