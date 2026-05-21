"""Cálculo de métricas sem depender obrigatoriamente do scikit-learn."""
from __future__ import annotations

from statistics import mean, median
from typing import Sequence

from src.domain.entities import LinhaResultadoComparativo, SumarioDesempenho


class BasicMetricsCalculator:
    """Calcula métricas de classificação, produtividade e custo de erro.

    A classe positiva adotada é "nao_conforme". Detectar corretamente uma peça
    não conforme equivale a verdadeiro positivo. Falsa aprovação é tratada como
    erro crítico e recebe peso maior no custo composto.
    """

    def calcular(self, linhas: Sequence[LinhaResultadoComparativo], agente: str) -> SumarioDesempenho:
        if not linhas:
            return SumarioDesempenho(agente, 0, 0, 0, 0, 0, 0, 0, 0, 0, {})

        pred_attr = "decisao_maquina" if agente == "maquina" else "decisao_humana_media"
        tempo_attr = "tempo_maquina_s" if agente == "maquina" else "tempo_humano_medio_s"

        vp = vn = fp = fn = 0
        tempos: list[float] = []
        for linha in linhas:
            real_nao_conforme = linha.classe_real == "nao_conforme"
            previsto_reprovado = getattr(linha, pred_attr) == "reprovada"
            tempos.append(float(getattr(linha, tempo_attr)))
            if real_nao_conforme and previsto_reprovado:
                vp += 1
            elif (not real_nao_conforme) and (not previsto_reprovado):
                vn += 1
            elif (not real_nao_conforme) and previsto_reprovado:
                fp += 1  # falsa rejeição
            elif real_nao_conforme and (not previsto_reprovado):
                fn += 1  # falsa aprovação crítica

        total = len(linhas)
        acuracia = (vp + vn) / total if total else 0.0
        precisao = vp / (vp + fp) if (vp + fp) else 0.0
        recall = vp / (vp + fn) if (vp + fn) else 0.0
        f1 = (2 * precisao * recall / (precisao + recall)) if (precisao + recall) else 0.0
        tempos_ord = sorted(tempos)
        tempo_medio = mean(tempos) if tempos else 0.0
        tempo_mediana = median(tempos) if tempos else 0.0
        tempo_p95 = self._percentil(tempos_ord, 0.95)
        tempo_p99 = self._percentil(tempos_ord, 0.99)
        produtividade = 3600 / tempo_medio if tempo_medio > 0 else 0.0
        custo_erro = fn * 5.0 + fp * 1.0

        return SumarioDesempenho(
            nome_agente=agente,
            total=total,
            acuracia=round(acuracia, 4),
            precisao=round(precisao, 4),
            recall=round(recall, 4),
            f1_score=round(f1, 4),
            falsas_aprovacoes=fn,
            falsas_rejeicoes=fp,
            tempo_medio_s=round(tempo_medio, 4),
            produtividade_pecas_h=round(produtividade, 2),
            matriz_confusao={"vp": vp, "vn": vn, "fp_falsa_rejeicao": fp, "fn_falsa_aprovacao": fn},
            tempo_mediana_s=round(tempo_mediana, 4),
            tempo_p95_s=round(tempo_p95, 4),
            tempo_p99_s=round(tempo_p99, 4),
            pecas_min=round(produtividade / 60.0, 2),
            custo_erro=round(custo_erro, 2),
        )

    @staticmethod
    def _percentil(valores: list[float], q: float) -> float:
        if not valores:
            return 0.0
        pos = min(len(valores) - 1, max(0, int(round((len(valores) - 1) * q))))
        return valores[pos]
