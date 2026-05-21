"""Relatório técnico resumido em Markdown."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from src.domain.entities import LinhaResultadoComparativo, SumarioDesempenho


class MarkdownSummaryWriter:
    """Gera um resumo textual pronto para uso no relatório acadêmico."""

    def salvar_sumario(self, destino: Path, linhas: list[LinhaResultadoComparativo], sumarios: list[SumarioDesempenho]) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        partes = ["# Relatório de Resultados da Simulação\n"]
        partes.append(f"Total de peças processadas: **{len(linhas)}**.\n")
        partes.append("## Métricas consolidadas\n")
        partes.append("| Agente | Acurácia | Precisão | Recall | F1-score | Falsas aprovações | Falsas rejeições | Tempo médio | Produtividade |\n")
        partes.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for s in sumarios:
            partes.append(
                f"| {s.nome_agente} | {s.acuracia:.2%} | {s.precisao:.2%} | {s.recall:.2%} | {s.f1_score:.2%} | "
                f"{s.falsas_aprovacoes} | {s.falsas_rejeicoes} | {s.tempo_medio_s:.2f} s | {s.produtividade_pecas_h:.1f} peças/h |\n"
            )
        partes.append("\n## Interpretação inicial\n")
        partes.append(
            "As falsas aprovações representam o erro mais crítico, pois indicam peças não conformes liberadas como aprovadas. "
            "As falsas rejeições representam perda produtiva ou retrabalho. O tempo médio e a produtividade permitem comparar a cadência operacional entre a célula automatizada e o modelo humano.\n"
        )
        destino.write_text("".join(partes), encoding="utf-8")
        return destino
