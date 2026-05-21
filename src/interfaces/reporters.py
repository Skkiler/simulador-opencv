"""Interfaces para exportação de relatórios."""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Iterable


class EscritorRelatorio(ABC):
    """Contrato para qualquer exportador de resultados."""

    @abstractmethod
    def salvar(self, linhas: Iterable[Any], destino: Path) -> Path:
        raise NotImplementedError
