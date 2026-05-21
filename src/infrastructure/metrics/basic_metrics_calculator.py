"""Cálculo de métricas sem depender obrigatoriamente do scikit-learn."""
from __future__ import annotations

from statistics import mean
from typing import Iterable, Sequence

from src.domain.entities import LinhaResultadoComparativo, SumarioDesempenho


class BasicMetricsCalculator:
    """Calcula métricas de classificação e produtividade.

    A classe positiva adotada é "nao_conforme". Assim, detectar corretamente
    uma peça não conforme equivale a um verdadeiro positivo.
    """

    def calcular(self, linhas: Sequence[LinhaResultadoComparativo], agente: str) -> SumarioDesempenho:
        if not linhas:
            return SumarioDesempenho(agente, 0, 0, 0, 0, 0, 0, 0, 0, 0, {})

        pred_attr = "decisao_maquina" if agente == "maquina" else "decisao_humana_media"
        tempo_attr = "tempo_maquina_s" if agente == "maquina" else "tempo_humano_medio_s"

        vp = vn = fp = fn = 0
        tempos = []
        for linha in linhas:
            real_nao_conforme = linha.classe_real == "nao_conforme"
            previsto_reprovado = getattr(linha, pred_attr) == "reprovada"
            tempos.append(float(getattr(linha, tempo_attr)))
            if real_nao_conforme and previsto_reprovado:
                vp += 1
            elif (not real_nao_conforme) and (not previsto_reprovado):
                vn += 1
            elif (not real_nao_conforme) and previsto_reprovado:
                fp += 1  # falsa rejeição na linguagem do relatório
            elif real_nao_conforme and (not previsto_reprovado):
                fn += 1  # falsa aprovação crítica

        total = len(linhas)
        acuracia = (vp + vn) / total if total else 0.0
        precisao = vp / (vp + fp) if (vp + fp) else 0.0
        recall = vp / (vp + fn) if (vp + fn) else 0.0
        f1 = (2 * precisao * recall / (precisao + recall)) if (precisao + recall) else 0.0
        tempo_medio = mean(tempos) if tempos else 0.0
        produtividade = 3600 / tempo_medio if tempo_medio > 0 else 0.0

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
        )
