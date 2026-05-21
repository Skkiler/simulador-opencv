"""Execução em lote para relatório técnico."""
from __future__ import annotations

import csv
import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

from src.application.factory import montar_componentes
from src.domain.entities import AmostraPeca
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.metrics.basic_metrics_calculator import BasicMetricsCalculator
from src.infrastructure.metrics.extended_metrics import ExtendedMetricsCalculator
from src.infrastructure.reports.csv_report_writer import CSVReportWriter
from src.infrastructure.reports.experiment_report_writer import ExperimentReportWriter
from src.simulation.industrial_line_engine import IndustrialLineEngine, LineOptions


class ExperimentRunner:
    """Roda simulações longas sem interface e gera artefatos de relatório."""

    def __init__(self, dataset: Path, config: ConfiguracaoSimulacao):
        self.dataset = Path(dataset)
        self.config = config

    def run(self, output_dir: Path, total: int | None = None) -> dict:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        celula, operadores, repo, inspetor = montar_componentes(self.dataset, self.config)
        base = repo.listar_amostras(None)
        amostras = self._expand_samples(base, total or self.config.limite_amostras)

        engine = IndustrialLineEngine(
            celula,
            operadores,
            amostras,
            LineOptions(
                intervalo=max(0.20, float(self.config.tempos_maquina.intervalo_entrada_s)),
                fator_tempo=1.0,
                quantidade_maquinas=max(1, min(3, int(self.config.quantidade_esteiras_maquina))),
                quantidade_humanos=max(1, min(9, int(self.config.quantidade_humanos))),
            ),
        )
        final_snapshot = engine.run_until_done(dt_wall=0.05)

        linhas = engine.comparative_rows()
        machine_results = engine.machine_results()
        human_results = engine.human_results()
        traces = engine.traces()

        CSVReportWriter().salvar(linhas, output_dir / "resultados_peca_a_peca.csv")
        self._salvar_manifest_usado(amostras, output_dir / "manifest_usado.csv")
        inspetor.salvar_perfil(output_dir / "perfil_visual_calibrado.json")

        calc = BasicMetricsCalculator()
        sum_maquina = calc.calcular(linhas, "maquina")
        sum_humanos = calc.calcular(linhas, "humanos")

        partial = final_snapshot.metrics_partial
        ext = ExtendedMetricsCalculator().calcular(
            linhas=linhas,
            machine_results=machine_results,
            human_results=human_results,
            traces=traces,
            elapsed_s=max(1e-6, float(final_snapshot.elapsed)),
            lanes=max(1, len(final_snapshot.machine_lanes)),
            humans=max(1, len(final_snapshot.humans)),
            util_maquina=float(partial.get("utilizacao_maquina", 0.0)),
            util_humanos=float(partial.get("utilizacao_humanos", 0.0)),
            wip_medio=float(partial.get("wip_medio", 0.0)),
            tempo_medio_fila=float(partial.get("tempo_medio_fila", 0.0)),
            gargalo_principal=str(partial.get("gargalo_principal", "indefinido")),
        )

        metricas_agregadas = {
            "maquina": asdict(sum_maquina),
            "humanos": asdict(sum_humanos),
            "sistema": ext,
        }
        (output_dir / "metricas_agregadas.json").write_text(
            json.dumps(metricas_agregadas, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        self._salvar_matriz_confusao(output_dir / "matriz_confusao.csv", asdict(sum_maquina), asdict(sum_humanos))
        self._salvar_resumo_operadores(output_dir / "resumo_operadores.csv", ext.get("resumo_operadores", []))
        self._salvar_resumo_gargalos(output_dir / "resumo_gargalos.csv", partial, ext)
        self._salvar_eventos(output_dir / "eventos.jsonl", traces)

        motivos = Counter(row.motivo_reprovacao_maquina or "OK" for row in linhas)
        ExperimentReportWriter().salvar(output_dir / "relatorio_resultados.md", ext, motivos.most_common(20))

        configuracao_execucao = {
            "dataset": str(self.dataset),
            "total_solicitado": int(total or self.config.limite_amostras),
            "total_processado": len(linhas),
            "config": asdict(self.config),
        }
        (output_dir / "configuracao_execucao.json").write_text(
            json.dumps(configuracao_execucao, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        return {
            "total": len(linhas),
            "saida": str(output_dir),
            "metricas": metricas_agregadas,
        }

    def _salvar_manifest_usado(self, amostras: list[AmostraPeca], destino: Path) -> None:
        rows = []
        for a in amostras:
            meta = dict(a.metadata or {})
            rows.append(
                {
                    "id_peca": a.id_peca,
                    "caminho_imagem": str(a.caminho_imagem),
                    "origem_real": meta.get("origem_real", meta.get("origem", a.origem)),
                    "classe_esperada": a.classe_esperada.value,
                    "tipo_defeito": a.tipo_defeito.value,
                    "massa_simulada_g": "" if a.massa_simulada_g is None else f"{float(a.massa_simulada_g):.4f}",
                    "dificuldade_visual": f"{float(a.dificuldade_visual):.4f}",
                    "status_catalogo": a.status_catalogo,
                    "transformacao_aplicada": meta.get("transformacao_aplicada", "nenhuma"),
                    "severidade_sintetica": meta.get("severidade_sintetica", "0.0"),
                    "afeta_geometria": meta.get("afeta_geometria", "nao"),
                    "afeta_textura": meta.get("afeta_textura", "nao"),
                    "afeta_iluminacao": meta.get("afeta_iluminacao", "nao"),
                    "uso_metodologico": meta.get("uso_metodologico", "teste"),
                    "seed": str(self.config.semente),
                    "observacao_proveniencia": meta.get("observacao_proveniencia", meta.get("proveniencia", "")),
                }
            )

        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["id_peca"])
            writer.writeheader()
            if rows:
                writer.writerows(rows)

    @staticmethod
    def _salvar_matriz_confusao(destino: Path, maquina: dict, humanos: dict) -> None:
        rows = [
            {
                "agente": "maquina",
                "vp": maquina.get("matriz_confusao", {}).get("vp", 0),
                "vn": maquina.get("matriz_confusao", {}).get("vn", 0),
                "fp": maquina.get("matriz_confusao", {}).get("fp_falsa_rejeicao", 0),
                "fn": maquina.get("matriz_confusao", {}).get("fn_falsa_aprovacao", 0),
            },
            {
                "agente": "humanos",
                "vp": humanos.get("matriz_confusao", {}).get("vp", 0),
                "vn": humanos.get("matriz_confusao", {}).get("vn", 0),
                "fp": humanos.get("matriz_confusao", {}).get("fp_falsa_rejeicao", 0),
                "fn": humanos.get("matriz_confusao", {}).get("fn_falsa_aprovacao", 0),
            },
        ]
        with destino.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def _salvar_resumo_operadores(destino: Path, rows: list[dict]) -> None:
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not rows:
            destino.write_text("", encoding="utf-8")
            return
        with destino.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def _salvar_resumo_gargalos(destino: Path, partial: dict, sistema: dict) -> None:
        rows = [
            {
                "gargalo_principal": sistema.get("gargalo_principal", partial.get("gargalo_principal", "indefinido")),
                "utilizacao_maquina": sistema.get("utilizacao_maquina", partial.get("utilizacao_maquina", 0.0)),
                "utilizacao_humanos": sistema.get("utilizacao_humanos", partial.get("utilizacao_humanos", 0.0)),
                "ociosidade": sistema.get("ociosidade", partial.get("ociosidade", 0.0)),
                "wip_medio": sistema.get("wip_medio", partial.get("wip_medio", 0.0)),
                "tempo_medio_fila": sistema.get("tempo_medio_fila", partial.get("tempo_medio_fila", 0.0)),
            }
        ]
        with destino.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def _salvar_eventos(destino: Path, traces) -> None:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", encoding="utf-8") as f:
            for t in traces:
                auto = t.machine_result
                human = t.human_result
                row = {
                    "id_peca": t.sample.id_peca,
                    "classe_esperada": t.sample.classe_esperada.value,
                    "tipo_defeito": t.sample.tipo_defeito.value,
                    "decisao_fisica": auto.decisao_fisica if auto else "",
                    "decisao_visual": auto.decisao_visual if auto else "",
                    "decisao_logica": auto.decisao_logica if auto else "",
                    "motivo_reprovacao": auto.motivo_reprovacao if auto else "",
                    "tempo_maquina_s": auto.tempo_total_s if auto else 0.0,
                    "tempo_humano_s": human.tempo_total_s if human else 0.0,
                    "fila_maquina_s": t.machine_queue_s,
                    "fila_humana_s": t.human_queue_s,
                    "score_anomalia": auto.resultado_visao.score_anomalia if auto else 0.0,
                    "atributos_visuais": auto.resultado_visao.atributos.como_dict() if auto else {},
                    "tags_relevantes": auto.tags_relevantes if auto else {},
                    "eventos": t.eventos,
                }
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    @staticmethod
    def _expand_samples(base_samples: list[AmostraPeca], target: int) -> list[AmostraPeca]:
        if not base_samples or target <= 0:
            return []
        return [replace(base_samples[i % len(base_samples)], id_peca=f"{base_samples[i % len(base_samples)].id_peca}__ensaio_{i+1:06d}") for i in range(target)]
