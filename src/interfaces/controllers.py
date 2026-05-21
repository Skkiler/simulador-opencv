"""Interfaces de controle da célula."""
from abc import ABC, abstractmethod

from src.domain.entities import AmostraPeca, ResultadoInspecaoAutomatizada


class ControladorCelula(ABC):
    """Contrato da célula automatizada."""

    @abstractmethod
    def processar(self, amostra: AmostraPeca) -> ResultadoInspecaoAutomatizada:
        raise NotImplementedError
