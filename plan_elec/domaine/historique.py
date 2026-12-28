"""Historique annuler / rétablir par instantanés (copies profondes de l'état)."""

import copy
from typing import Any, List, Optional


class Historique:
    """Pile d'instantanés. Indépendant de Qt : testable seul.

    Usage : appeler `enregistrer(etat)` AVANT chaque modification, puis
    `annuler(etat_courant)` / `retablir(etat_courant)` qui renvoient l'état à
    restaurer (ou None s'il n'y a rien à faire).
    """

    def __init__(self, limite: int = 100):
        self.limite = limite
        self._annuler: List[Any] = []
        self._retablir: List[Any] = []

    @property
    def peut_annuler(self) -> bool:
        return bool(self._annuler)

    @property
    def peut_retablir(self) -> bool:
        return bool(self._retablir)

    def enregistrer(self, etat) -> None:
        self._annuler.append(copy.deepcopy(etat))
        if len(self._annuler) > self.limite:
            self._annuler.pop(0)
        self._retablir.clear()

    def annuler(self, etat_courant) -> Optional[Any]:
        if not self._annuler:
            return None
        self._retablir.append(copy.deepcopy(etat_courant))
        return self._annuler.pop()

    def retablir(self, etat_courant) -> Optional[Any]:
        if not self._retablir:
            return None
        self._annuler.append(copy.deepcopy(etat_courant))
        return self._retablir.pop()

    def vider(self) -> None:
        self._annuler.clear()
        self._retablir.clear()
