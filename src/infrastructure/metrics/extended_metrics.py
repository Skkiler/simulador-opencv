"""Métricas estendidas para ensaio industrial em lote."""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean
from typing import Iterable

from src.domain.entities import LinhaResultadoComparativo, ResultadoInspecaoAutomatizada, ResultadoInspecaoHumana
from src.domain.enums import StatusHumano


class ExtendedMetricsCalculator:
    """Calcula métricas operacionais, qualidade e custo composto."""

    def calcular(
        self,
        linhas: list[LinhaResultadoComparativo],
        machine_results: list[ResultadoInspecaoAutomatizada],
        human_results: list[ResultadoInspecaoHumana],
        traces: Iterable,
        elapsed_s: float,
        lanes: int,
        humans: int,
        util_maquina: float,
        util_humanos: float,
        wip_medio: float,
        tempo_medio_fila: float,
        gargalo_principal: str,
        peso_critico: float = 5.0,
        peso_produtivo: float = 1.0,
    ) -> dict:
        total = len(linhas)
        if total == 0:
            return {
                "total": 0,
                "sucesso": 0,
                "falsas_aprovacoes": 0,
                "falsas_rejeicoes": 0,
                "acuracia": 0.0,
                "precisao": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "matriz_confusao": {"vp": 0, "vn": 0, "fp": 0, "fn": 0},
            }

        vp = vn = fp = fn = 0
        tempos = []
        for row in linhas:
            real_nc = row.classe_real == "nao_conforme"
            prev_ng = row.decisao_maquina == "reprovada"
            tempos.append(float(row.tempo_maquina_s))
            if real_nc and prev_ng:
                vp += 1
            elif (not real_nc) and (not prev_ng):
                vn += 1
            elif (not real_nc) and prev_ng:
                fp += 1
            elif real_nc and (not prev_ng):
                fn += 1

        acuracia = (vp + vn) / total if total else 0.0
        precisao = vp / (vp + fp) if (vp + fp) else 0.0
        recall = vp / (vp + fn) if (vp + fn) else 0.0
        f1 = (2 * precisao * recall / (precisao + recall)) if (precisao + recall) else 0.0

        tempos_sorted = sorted(tempos)
        tempo_medio = mean(tempos) if tempos else 0.0
        tempo_mediana = self._percentil(tempos_sorted, 0.50)
        tempo_p95 = self._percentil(tempos_sorted, 0.95)
        tempo_p99 = self._percentil(tempos_sorted, 0.99)

        pecas_h = (total / elapsed_s) * 3600.0 if elapsed_s > 0 else 0.0
        pecas_min = pecas_h / 60.0

        falha_segmentacao = sum(1 for r in machine_results if r.resultado_visao.falha_segmentacao)
        furo_nao_detectado = sum(1 for r in machine_results if not r.resultado_visao.furo_detectado)

        score_por_classe = defaultdict(list)
        for row in linhas:
            score_por_classe[row.classe_real].append(float(row.score_anomalia))
        score_medio_por_classe = {k: round(mean(v), 5) for k, v in score_por_classe.items() if v}

        tipo_hits = Counter()
        tipo_total = Counter()
        for row in linhas:
            tipo_total[row.tipo_defeito] += 1
            if row.maquina_acertou:
                tipo_hits[row.tipo_defeito] += 1
        acuracia_por_tipo = {
            t: round(tipo_hits[t] / tipo_total[t], 4) if tipo_total[t] else 0.0
            for t in sorted(tipo_total)
        }

        fila_machine = [float(getattr(t, "machine_queue_s", 0.0)) for t in traces]
        fila_human = [float(getattr(t, "human_queue_s", 0.0)) for t in traces]
        tempo_fila_media = (mean(fila_machine) if fila_machine else 0.0) + (mean(fila_human) if fila_human else 0.0)

        # Utilização e ociosidade com base no tempo simulado total.
        util_m = max(0.0, min(1.0, util_maquina))
        util_h = max(0.0, min(1.0, util_humanos))
        ociosidade = max(0.0, min(1.0, 1.0 - max(util_m, util_h)))

        custo_total = fn * peso_critico + fp * peso_produtivo

        por_operador: dict[str, dict] = {}
        for hr in human_results:
            op = por_operador.setdefault(
                hr.nome_operador,
                {
                    "total": 0,
                    "acertos": 0,
                    "falsas_aprovacoes": 0,
                    "falsas_rejeicoes": 0,
                    "tempo_s": [],
                    "fadiga": [],
                    "duvida": 0,
                    "distracao": 0,
                },
            )
            op["total"] += 1
            op["tempo_s"].append(float(hr.tempo_total_s))
            op["fadiga"].append(float(hr.fadiga))
            # Taxas comportamentais devem seguir o estado sorteado, não apenas
            # thresholds numéricos; caso contrário, podem aparecer zeradas mesmo
            # quando o modelo passou por dúvida/distração em nível discreto.
            op["duvida"] += 1 if hr.status == StatusHumano.EM_DUVIDA else 0
            op["distracao"] += 1 if hr.status == StatusHumano.DISTRAIDO else 0

        # Acerto por operador deve ser comparado ao gabarito da peça, não à decisão
        # humana agregada. Comparar com a decisão média infla artificialmente a
        # acurácia quando todos os humanos erram da mesma forma.
        row_by_id = {r.id_peca: r for r in linhas}
        motivos_erro_humano = Counter()
        for hr in human_results:
            row = row_by_id.get(hr.id_peca)
            if row is None:
                continue
            real_nc = row.classe_real == "nao_conforme"
            prev_ng = hr.decisao.value == "reprovada"
            acertou = (real_nc and prev_ng) or ((not real_nc) and (not prev_ng))
            if acertou:
                por_operador[hr.nome_operador]["acertos"] += 1
            elif real_nc and (not prev_ng):
                por_operador[hr.nome_operador]["falsas_aprovacoes"] += 1
            elif (not real_nc) and prev_ng:
                por_operador[hr.nome_operador]["falsas_rejeicoes"] += 1
            if hr.motivo_erro:
                motivos_erro_humano[hr.motivo_erro] += 1

        resumo_operadores = []
        for nome, v in sorted(por_operador.items()):
            total_op = max(1, int(v["total"]))
            resumo_operadores.append(
                {
                    "operador": nome,
                    "total": total_op,
                    "acuracia": round(v["acertos"] / total_op, 4),
                    "falsas_aprovacoes": int(v["falsas_aprovacoes"]),
                    "falsas_rejeicoes": int(v["falsas_rejeicoes"]),
                    "tempo_medio_s": round(mean(v["tempo_s"]) if v["tempo_s"] else 0.0, 4),
                    "fadiga_media": round(mean(v["fadiga"]) if v["fadiga"] else 0.0, 4),
                    "fadiga_final": round(v["fadiga"][-1] if v["fadiga"] else 0.0, 4),
                    "taxa_duvida": round(v["duvida"] / total_op, 4),
                    "taxa_distracao": round(v["distracao"] / total_op, 4),
                    "produtividade_pecas_h": round((total_op / elapsed_s) * 3600.0 if elapsed_s > 0 else 0.0, 2),
                }
            )

        return {
            "total": total,
            "sucesso": vp + vn,
            "falsas_aprovacoes": fn,
            "falsas_rejeicoes": fp,
            "acuracia": round(acuracia, 4),
            "precisao": round(precisao, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "matriz_confusao": {"vp": vp, "vn": vn, "fp": fp, "fn": fn},
            "tempo_medio_s": round(tempo_medio, 4),
            "tempo_mediana_s": round(tempo_mediana, 4),
            "tempo_p95_s": round(tempo_p95, 4),
            "tempo_p99_s": round(tempo_p99, 4),
            "pecas_min": round(pecas_min, 3),
            "pecas_h": round(pecas_h, 3),
            "utilizacao_maquina": round(util_m, 4),
            "utilizacao_humanos": round(util_h, 4),
            "ociosidade": round(ociosidade, 4),
            "wip_medio": round(float(wip_medio), 4),
            "tempo_medio_fila": round(float(max(tempo_medio_fila, tempo_fila_media)), 4),
            "gargalo_principal": gargalo_principal,
            "falha_segmentacao": falha_segmentacao,
            "furo_nao_detectado": furo_nao_detectado,
            "score_medio_anomalia_por_classe": score_medio_por_classe,
            "acuracia_por_tipo_defeito": acuracia_por_tipo,
            "custo_composto": {
                "peso_critico": peso_critico,
                "peso_produtivo": peso_produtivo,
                "custo_total": round(custo_total, 4),
            },
            "resumo_operadores": resumo_operadores,
            "motivos_erro_humano": dict(motivos_erro_humano),
            "capacidade": {
                "maquinas": lanes,
                "humanos": humans,
                "elapsed_s": round(elapsed_s, 4),
            },
        }

    @staticmethod
    def _percentil(valores: list[float], q: float) -> float:
        if not valores:
            return 0.0
        pos = min(len(valores) - 1, max(0, int(round((len(valores) - 1) * q))))
        return float(valores[pos])
