"""Célula automatizada com chamada real ao inspetor OpenCV."""
from __future__ import annotations

import random

from src.domain.entities import AmostraPeca, ResultadoInspecaoAutomatizada
from src.domain.enums import DecisaoInspecao
from src.domain.value_objects import ConfiguracaoTemposMaquina
from src.interfaces.controllers import ControladorCelula
from src.interfaces.inspectors import InspetorVisao
from src.interfaces.sensors import SensorMassa


class AutomatedInspectionCell(ControladorCelula):
    """Executa pesagem + visão e consolida decisão lógica de célula."""

    def __init__(self, sensor_massa: SensorMassa, inspetor_visao: InspetorVisao, tempos: ConfiguracaoTemposMaquina, semente: int = 42):
        self.sensor_massa = sensor_massa
        self.inspetor_visao = inspetor_visao
        self.tempos = tempos
        self.rng = random.Random(semente)

    def processar(self, amostra: AmostraPeca) -> ResultadoInspecaoAutomatizada:
        massa = self.sensor_massa.medir(amostra)
        visao = self.inspetor_visao.inspecionar(amostra)

        decisao_fisica = "MASSA_OK" if massa.massa_ok else "MASSA_NG"

        motivos_visuais = list(dict.fromkeys(visao.motivos_reprovacao or []))
        if visao.falha_segmentacao and "falha_segmentacao" not in motivos_visuais:
            motivos_visuais.insert(0, "falha_segmentacao")

        decisao_visual = "VISAO_OK" if not motivos_visuais else f"VISAO_NG[{'+'.join(motivos_visuais)}]"
        falha_celula = visao.falha_segmentacao

        aprovado = massa.massa_ok and visao.geometria_ok and visao.integridade_ok and (not falha_celula)
        decisao = DecisaoInspecao.APROVADA if aprovado else DecisaoInspecao.REPROVADA
        decisao_logica = "LOGICA_APROVA" if aprovado else "LOGICA_REPROVA"

        motivos = []
        if not massa.massa_ok:
            motivos.append("massa")
        motivos.extend(motivos_visuais)
        motivo_reprovacao = "OK" if aprovado else "NG por " + ", ".join(sorted(set(motivos)))

        etapas = {
            "entrada_pesagem": self._tempo(self.tempos.transporte_entrada_pesagem_s),
            "pesagem": self._tempo(self.tempos.pesagem_s),
            "pesagem_visao": self._tempo(self.tempos.transporte_pesagem_visao_s),
            "captura": self._tempo(self.tempos.captura_s),
            "opencv_real": max(0.001, visao.tempo_processamento_s),
            "visao_decisao": self._tempo(self.tempos.transporte_visao_decisao_s),
            "decisao": self._tempo(self.tempos.decisao_s),
            "rejeicao": self._tempo(self.tempos.rejeicao_s) if not aprovado else 0.0,
        }

        tags_relevantes = {
            "MASSA_OK": massa.massa_ok,
            "MASSA_NG": not massa.massa_ok,
            "VISION_DONE": True,
            "VISION_OK": visao.geometria_ok and visao.integridade_ok and (not visao.falha_segmentacao),
            "VISION_NG": not (visao.geometria_ok and visao.integridade_ok and (not visao.falha_segmentacao)),
            "FALHA_VISAO": visao.falha_segmentacao,
            "Q_APROVA": aprovado,
            "Q_REJEITA": not aprovado,
        }

        return ResultadoInspecaoAutomatizada(
            id_peca=amostra.id_peca,
            classe_esperada=amostra.classe_esperada,
            decisao=decisao,
            resultado_visao=visao,
            resultado_massa=massa,
            tempo_total_s=round(sum(etapas.values()), 4),
            aprovado=aprovado,
            etapas_tempos_s=etapas,
            eventos=[
                f"fisica={decisao_fisica}",
                f"visual={decisao_visual}",
                f"logica={decisao_logica}",
                f"opencv={visao.tempo_processamento_s:.4f}s",
                f"score={visao.score_anomalia:.5f}",
                f"motivo={motivo_reprovacao}",
            ],
            decisao_fisica=decisao_fisica,
            decisao_visual=decisao_visual,
            decisao_logica=decisao_logica,
            motivo_reprovacao=motivo_reprovacao,
            tags_relevantes=tags_relevantes,
        )

    def _tempo(self, base: float) -> float:
        return round(max(0.01, base + self.rng.uniform(0, self.tempos.jitter_max_s)), 4)
