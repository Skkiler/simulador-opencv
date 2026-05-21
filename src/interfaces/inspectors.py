"""Interfaces dos agentes de inspeção."""
from abc import ABC, abstractmethod
from typing import Iterable

from src.domain.entities import AmostraPeca, ResultadoInspecaoHumana, ResultadoVisao
from src.domain.value_objects import PerfilReferenciaVisual


class InspetorVisao(ABC):
    """Contrato para inspeção visual automática."""

    @abstractmethod
    def calibrar(self, amostras_conformes: Iterable[AmostraPeca]) -> PerfilReferenciaVisual:
        """Calibra faixas de referência a partir de peças conformes."""
        raise NotImplementedError

    @abstractmethod
    def inspecionar(self, amostra: AmostraPeca) -> ResultadoVisao:
        """Processa uma imagem e retorna sinais visuais/geométricos."""
        raise NotImplementedError


class InspetorHumano(ABC):
    """Contrato para qualquer modelo de operador humano."""

    @abstractmethod
    def inspecionar(self, amostra: AmostraPeca) -> ResultadoInspecaoHumana:
        """Inspeciona uma peça segundo o modelo humano parametrizado."""
        raise NotImplementedError
