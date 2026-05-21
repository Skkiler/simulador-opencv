"""Relatório Markdown detalhado para ensaio em lote."""
from __future__ import annotations

from pathlib import Path


class ExperimentReportWriter:
    """Escreve um relatório textual com métricas e rastreabilidade."""

    def salvar(self, destino: Path, metricas: dict, top_motivos: list[tuple[str, int]]) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# Relatório de Ensaio em Lote",
            "",
            "## Métricas obrigatórias",
            f"- Total: {metricas.get('total', 0)}",
            f"- Sucesso: {metricas.get('sucesso', 0)}",
            f"- Falsas aprovações: {metricas.get('falsas_aprovacoes', 0)}",
            f"- Falsas rejeições: {metricas.get('falsas_rejeicoes', 0)}",
            f"- Acurácia: {metricas.get('acuracia', 0.0):.2%}",
            f"- Precisão: {metricas.get('precisao', 0.0):.2%}",
            f"- Recall: {metricas.get('recall', 0.0):.2%}",
            f"- F1-score: {metricas.get('f1_score', 0.0):.2%}",
            f"- Tempo médio: {metricas.get('tempo_medio_s', 0.0):.4f}s",
            f"- Mediana: {metricas.get('tempo_mediana_s', 0.0):.4f}s",
            f"- P95: {metricas.get('tempo_p95_s', 0.0):.4f}s",
            f"- P99: {metricas.get('tempo_p99_s', 0.0):.4f}s",
            f"- Peças/min: {metricas.get('pecas_min', 0.0):.3f}",
            f"- Peças/h: {metricas.get('pecas_h', 0.0):.3f}",
            f"- Utilização máquina: {metricas.get('utilizacao_maquina', 0.0):.2%}",
            f"- Utilização humanos: {metricas.get('utilizacao_humanos', 0.0):.2%}",
            f"- Ociosidade: {metricas.get('ociosidade', 0.0):.2%}",
            f"- WIP médio: {metricas.get('wip_medio', 0.0):.3f}",
            f"- Tempo médio em fila: {metricas.get('tempo_medio_fila', 0.0):.4f}s",
            f"- Gargalo principal: {metricas.get('gargalo_principal', 'indefinido')}",
            f"- Falha de segmentação: {metricas.get('falha_segmentacao', 0)}",
            f"- Furo não detectado: {metricas.get('furo_nao_detectado', 0)}",
            "",
            "## Matriz de confusão (máquina)",
            f"- VP: {metricas.get('matriz_confusao', {}).get('vp', 0)}",
            f"- VN: {metricas.get('matriz_confusao', {}).get('vn', 0)}",
            f"- FP: {metricas.get('matriz_confusao', {}).get('fp', 0)}",
            f"- FN: {metricas.get('matriz_confusao', {}).get('fn', 0)}",
            "",
            "## Custo composto",
            f"- Peso crítico (falsa aprovação): {metricas.get('custo_composto', {}).get('peso_critico', 0)}",
            f"- Peso produtivo (falsa rejeição): {metricas.get('custo_composto', {}).get('peso_produtivo', 0)}",
            f"- Custo total: {metricas.get('custo_composto', {}).get('custo_total', 0)}",
            "",
            "## Motivos de reprovação mais frequentes",
        ]
        for motivo, total in top_motivos[:12]:
            lines.append(f"- {motivo}: {total}")

        score_cls = metricas.get("score_medio_anomalia_por_classe", {})
        if score_cls:
            lines.append("")
            lines.append("## Score médio de anomalia por classe")
            for classe, score in score_cls.items():
                lines.append(f"- {classe}: {score}")

        acc_tipo = metricas.get("acuracia_por_tipo_defeito", {})
        if acc_tipo:
            lines.append("")
            lines.append("## Acurácia por tipo de defeito")
            for tipo, acc in acc_tipo.items():
                lines.append(f"- {tipo}: {acc:.2%}")

        destino.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return destino
