"""Geração de logs técnicos detalhados da simulação.

O módulo registra o caminho decisório da célula e dos operadores humanos de
forma legível para acompanhamento em seminário e para auditoria posterior. Ele
não altera a simulação; apenas transforma resultados já calculados em eventos.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from src.domain.entities import AmostraPeca, ResultadoInspecaoAutomatizada, ResultadoInspecaoHumana


class SimulationLogger:
    """Exporta logs operacionais em JSONL e Markdown.

    JSONL é usado porque cada linha é um evento completo e independente. Isso
    facilita leitura incremental, filtragem por peça e futura integração com
    ferramentas de análise.
    """

    def salvar_jsonl(
        self,
        destino: Path,
        amostras: Iterable[AmostraPeca],
        resultados_maquina: Iterable[ResultadoInspecaoAutomatizada],
        resultados_humanos: Iterable[list[ResultadoInspecaoHumana]],
    ) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", encoding="utf-8") as f:
            for evento in self._eventos(amostras, resultados_maquina, resultados_humanos):
                f.write(json.dumps(evento, ensure_ascii=False) + "\n")
        return destino

    def salvar_markdown(
        self,
        destino: Path,
        amostras: Iterable[AmostraPeca],
        resultados_maquina: Iterable[ResultadoInspecaoAutomatizada],
        resultados_humanos: Iterable[list[ResultadoInspecaoHumana]],
    ) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        partes = ["# Log técnico detalhado da simulação\n\n"]
        for evento in self._eventos(amostras, resultados_maquina, resultados_humanos):
            maquina = evento["maquina"]
            partes.append(f"## {evento['id_peca']}\n\n")
            partes.append(f"Classe esperada: **{evento['classe_real']}** · defeito: **{evento['tipo_defeito']}**\n\n")
            partes.append(
                f"Máquina: **{maquina['decisao']}** · massa={maquina['massa_g']} g · "
                f"anomalia={maquina['score_anomalia']} · confiança={maquina['confianca']} · "
                f"tempo={maquina['tempo_total_s']} s\n\n"
            )
            partes.append("Etapas da máquina: " + ", ".join(f"{k}={v}s" for k, v in maquina["etapas_tempos_s"].items()) + "\n\n")
            if maquina["observacoes_visao"]:
                partes.append("Observações da visão: " + "; ".join(maquina["observacoes_visao"]) + "\n\n")
            partes.append("Operadores:\n\n")
            for h in evento["humanos"]:
                partes.append(
                    f"- {h['operador']}: {h['decisao']} · status={h['status']} · "
                    f"confiança={h['confianca']} · fadiga={h['fadiga']} · dúvida={h['duvida']} · "
                    f"distração={h['distracao']} · tempo={h['tempo_total_s']} s\n"
                )
            partes.append("\n")
        destino.write_text("".join(partes), encoding="utf-8")
        return destino

    def _eventos(
        self,
        amostras: Iterable[AmostraPeca],
        resultados_maquina: Iterable[ResultadoInspecaoAutomatizada],
        resultados_humanos: Iterable[list[ResultadoInspecaoHumana]],
    ):
        for amostra, maquina, humanos in zip(amostras, resultados_maquina, resultados_humanos):
            attrs = maquina.resultado_visao.atributos
            yield {
                "id_peca": amostra.id_peca,
                "classe_real": amostra.classe_esperada.value,
                "tipo_defeito": amostra.tipo_defeito.value,
                "origem": amostra.origem,
                "maquina": {
                    "decisao": maquina.decisao.value,
                    "aprovado": maquina.aprovado,
                    "tempo_total_s": round(maquina.tempo_total_s, 4),
                    "massa_g": round(maquina.resultado_massa.massa_g, 4),
                    "massa_ok": maquina.resultado_massa.massa_ok,
                    "score_anomalia": round(maquina.resultado_visao.score_anomalia, 4),
                    "confianca": round(maquina.resultado_visao.score_confianca, 4),
                    "geometria_ok": maquina.resultado_visao.geometria_ok,
                    "integridade_ok": maquina.resultado_visao.integridade_ok,
                    "furo_detectado": maquina.resultado_visao.furo_detectado,
                    "atributos": attrs.como_dict(),
                    "observacoes_visao": maquina.resultado_visao.observacoes,
                    "etapas_tempos_s": maquina.etapas_tempos_s,
                },
                "humanos": [
                    {
                        "operador": h.nome_operador,
                        "decisao": h.decisao.value,
                        "tempo_total_s": round(h.tempo_total_s, 4),
                        "status": h.status.value,
                        "confianca": round(h.confianca, 4),
                        "fadiga": round(h.fadiga, 4),
                        "distracao": round(h.distracao, 4),
                        "duvida": round(h.duvida, 4),
                        "observacoes": h.observacoes,
                    }
                    for h in humanos
                ],
            }
