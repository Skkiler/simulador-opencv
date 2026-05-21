"""Motor principal da simulação comparativa."""
from __future__ import annotations

from statistics import mean
from typing import Iterable, List

from src.domain.entities import (
    AmostraPeca,
    LinhaResultadoComparativo,
    ResultadoInspecaoAutomatizada,
    ResultadoInspecaoHumana,
)
from src.domain.enums import ClasseReal, DecisaoInspecao
from src.interfaces.controllers import ControladorCelula
from src.interfaces.inspectors import InspetorHumano


class SimulationEngine:
    """Coordena máquina e operadores humanos sem depender de implementações concretas."""

    def __init__(self, celula: ControladorCelula, operadores: Iterable[InspetorHumano]):
        self.celula = celula
        self.operadores = list(operadores)

    def executar(self, amostras: Iterable[AmostraPeca]) -> tuple[list[ResultadoInspecaoAutomatizada], list[list[ResultadoInspecaoHumana]], list[LinhaResultadoComparativo]]:
        resultados_maquina: list[ResultadoInspecaoAutomatizada] = []
        resultados_humanos: list[list[ResultadoInspecaoHumana]] = []
        linhas: list[LinhaResultadoComparativo] = []

        for amostra in amostras:
            r_auto = self.celula.processar(amostra)
            r_humanos = [op.inspecionar(amostra) for op in self.operadores]
            resultados_maquina.append(r_auto)
            resultados_humanos.append(r_humanos)
            linhas.append(self._linha(amostra, r_auto, r_humanos))

        return resultados_maquina, resultados_humanos, linhas

    def _linha(self, amostra: AmostraPeca, r_auto: ResultadoInspecaoAutomatizada, r_humanos: List[ResultadoInspecaoHumana]) -> LinhaResultadoComparativo:
        decisao_humana_media = self._decisao_por_votacao(r_humanos)
        tempo_humano = mean([r.tempo_total_s for r in r_humanos]) if r_humanos else 0.0
        return LinhaResultadoComparativo(
            id_peca=amostra.id_peca,
            classe_real=amostra.classe_esperada.value,
            tipo_defeito=amostra.tipo_defeito.value,
            massa_g=r_auto.resultado_massa.massa_g,
            decisao_maquina=r_auto.decisao.value,
            decisao_humana_media=decisao_humana_media.value,
            tempo_maquina_s=r_auto.tempo_total_s,
            tempo_humano_medio_s=round(tempo_humano, 4),
            score_anomalia=r_auto.resultado_visao.score_anomalia,
            score_confianca_maquina=r_auto.resultado_visao.score_confianca,
            maquina_acertou=self._decisao_correta(amostra.classe_esperada) == r_auto.decisao,
            humanos_acertaram_media=self._decisao_correta(amostra.classe_esperada) == decisao_humana_media,
            motivo_reprovacao_maquina=r_auto.motivo_reprovacao,
            decisao_fisica=r_auto.decisao_fisica,
            decisao_visual=r_auto.decisao_visual,
            decisao_logica=r_auto.decisao_logica,
        )

    @staticmethod
    def _decisao_correta(classe: ClasseReal) -> DecisaoInspecao:
        return DecisaoInspecao.APROVADA if classe == ClasseReal.CONFORME else DecisaoInspecao.REPROVADA

    @staticmethod
    def _decisao_por_votacao(resultados: List[ResultadoInspecaoHumana]) -> DecisaoInspecao:
        aprovacoes = sum(1 for r in resultados if r.decisao == DecisaoInspecao.APROVADA)
        reprovacoes = len(resultados) - aprovacoes
        return DecisaoInspecao.APROVADA if aprovacoes >= reprovacoes else DecisaoInspecao.REPROVADA
