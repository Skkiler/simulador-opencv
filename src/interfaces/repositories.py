"""Interfaces de repositório.

O simulador depende destas abstrações, não de caminhos ou formatos concretos.
"""
from abc import ABC, abstractmethod
from typing import List

from src.domain.entities import AmostraPeca


class RepositorioAmostras(ABC):
    """Contrato para qualquer fonte de peças: MVTec, sintética ou futura bancada."""

    @abstractmethod
    def listar_amostras(self, limite: int | None = None) -> List[AmostraPeca]:
        """Retorna a sequência de peças que será processada."""
        raise NotImplementedError
