"""Sensor de massa simulado.

O sensor simula uma célula de carga. Ele não utiliza a imagem para inferir massa;
atribui um valor plausível conforme a configuração do experimento.
"""
from __future__ import annotations

import random

from src.domain.entities import AmostraPeca, ResultadoMassa
from src.domain.enums import ClasseReal
from src.domain.value_objects import ConfiguracaoMassa
from src.interfaces.sensors import SensorMassa


class SimulatedMassSensor(SensorMassa):
    """Gera uma leitura de massa válida e rastreável para cada peça."""

    def __init__(self, config: ConfiguracaoMassa, semente: int = 42):
        self.config = config
        self.rng = random.Random(semente)

    def medir(self, amostra: AmostraPeca) -> ResultadoMassa:
        nominal = self.config.massa_nominal_g
        tolerancia = self.config.tolerancia_g
        minimo = nominal - tolerancia
        maximo = nominal + tolerancia

        if amostra.massa_simulada_g is not None:
            massa = float(amostra.massa_simulada_g)
            return ResultadoMassa(round(massa, 4), minimo <= massa <= maximo, minimo, maximo)

        deve_sair_da_faixa = (
            amostra.classe_esperada == ClasseReal.NAO_CONFORME
            and self.rng.random() < self.config.prob_massa_fora_em_defeito
        )

        if deve_sair_da_faixa:
            lado = -1 if self.rng.random() < 0.5 else 1
            massa = nominal + lado * self.rng.uniform(tolerancia * 1.10, tolerancia * 2.50)
        else:
            sigma = self.config.desvio_padrao_conforme_g
            massa = self.rng.gauss(nominal, sigma)
            # Mantém uma leitura válida e fisicamente plausível.
            massa = max(nominal * 0.65, min(nominal * 1.35, massa))

        amostra.massa_simulada_g = massa
        return ResultadoMassa(
            massa_g=round(massa, 4),
            massa_ok=minimo <= massa <= maximo,
            limite_inferior_g=minimo,
            limite_superior_g=maximo,
        )
