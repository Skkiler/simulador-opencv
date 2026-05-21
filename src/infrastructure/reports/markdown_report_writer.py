"""Relatório técnico resumido em Markdown."""
from __future__ import annotations

from pathlib import Path

from src.domain.entities import LinhaResultadoComparativo, SumarioDesempenho


class MarkdownSummaryWriter:
    """Gera um resumo textual pronto para uso no relatório acadêmico."""

    def salvar_sumario(self, destino: Path, linhas: list[LinhaResultadoComparativo], sumarios: list[SumarioDesempenho]) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        partes = ["# Relatório de Resultados da Simulação\n"]
        partes.append(f"Total de peças processadas: **{len(linhas)}**.\n")
        partes.append("## Métricas consolidadas\n")
        partes.append("| Agente | Acurácia | Precisão | Recall | F1 | Falsa aprovação | Falsa rejeição | Média | Mediana | P95 | P99 | peças/min | peças/h | Custo erro |\n")
        partes.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for s in sumarios:
            partes.append(
                f"| {s.nome_agente} | {s.acuracia:.2%} | {s.precisao:.2%} | {s.recall:.2%} | {s.f1_score:.2%} | "
                f"{s.falsas_aprovacoes} | {s.falsas_rejeicoes} | {s.tempo_medio_s:.2f}s | {s.tempo_mediana_s:.2f}s | {s.tempo_p95_s:.2f}s | {s.tempo_p99_s:.2f}s | "
                f"{s.pecas_min:.1f} | {s.produtividade_pecas_h:.1f} | {s.custo_erro:.1f} |\n"
            )
        partes.append("\n## Matriz de confusão\n")
        for s in sumarios:
            partes.append(f"### {s.nome_agente}\n")
            partes.append(f"- VP: {s.matriz_confusao.get('vp', 0)}\n")
            partes.append(f"- VN: {s.matriz_confusao.get('vn', 0)}\n")
            partes.append(f"- FP / falsa rejeição: {s.matriz_confusao.get('fp_falsa_rejeicao', 0)}\n")
            partes.append(f"- FN / falsa aprovação: {s.matriz_confusao.get('fn_falsa_aprovacao', 0)}\n")
        partes.append("\n## Rastreabilidade da decisão da máquina\n")
        motivos = {}
        for linha in linhas:
            motivo = linha.motivo_reprovacao_maquina or "OK"
            motivos[motivo] = motivos.get(motivo, 0) + 1
        for motivo, total in sorted(motivos.items(), key=lambda x: (-x[1], x[0])):
            partes.append(f"- {motivo}: {total}\n")
        partes.append("\n## Interpretação inicial\n")
        partes.append(
            "As falsas aprovações representam o erro mais crítico, pois indicam peças não conformes liberadas como aprovadas. "
            "As falsas rejeições representam perda produtiva ou retrabalho. O custo composto considera falsa aprovação com peso maior, "
            "permitindo discutir segurança de qualidade, produtividade e risco de liberação de defeito.\n"
        )
        destino.write_text("".join(partes), encoding="utf-8")
        return destino
