"""Interfaces de sensores simulados."""
from abc import ABC, abstractmethod

from src.domain.entities import AmostraPeca, ResultadoMassa


class SensorMassa(ABC):
    """Contrato para qualquer estação de pesagem, real ou simulada."""

    @abstractmethod
    def medir(self, amostra: AmostraPeca) -> ResultadoMassa:
        raise NotImplementedError
