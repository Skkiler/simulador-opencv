"""Motor industrial desacoplado da interface Qt.

Executa esteira, filas, CLP, decisões e operadores humanos por tempo simulado.
A interface deve consumir snapshots, sem conter regra operacional.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from src.domain.entities import (
    AmostraPeca,
    LinhaResultadoComparativo,
    ResultadoInspecaoAutomatizada,
    ResultadoInspecaoHumana,
)
from src.domain.enums import ClasseReal, DecisaoInspecao
from src.simulation.plc_controller import PlcController, PlcTags


@dataclass(slots=True)
class ScoreIndustrial:
    total: int = 0
    sucesso: int = 0
    aprovado_errado: int = 0
    reprovado_errado: int = 0
    tempo_total: float = 0.0

    def add(self, real: ClasseReal, decisao: DecisaoInspecao, tempo: float) -> None:
        self.total += 1
        self.tempo_total += max(0.01, tempo)
        correta = DecisaoInspecao.APROVADA if real == ClasseReal.CONFORME else DecisaoInspecao.REPROVADA
        if decisao == correta:
            self.sucesso += 1
        elif real == ClasseReal.NAO_CONFORME and decisao == DecisaoInspecao.APROVADA:
            self.aprovado_errado += 1
        elif real == ClasseReal.CONFORME and decisao == DecisaoInspecao.REPROVADA:
            self.reprovado_errado += 1

    @property
    def pct(self) -> float:
        return self.sucesso / self.total if self.total else 0.0

    @property
    def pmin(self) -> float:
        media = self.tempo_total / self.total if self.total else 0.0
        return 60.0 / media if media > 0 else 0.0

    @property
    def ph(self) -> float:
        return self.pmin * 60.0


@dataclass(slots=True)
class PieceTrace:
    sample: AmostraPeca
    machine_queue_s: float = 0.0
    human_queue_s: float = 0.0
    machine_result: Optional[ResultadoInspecaoAutomatizada] = None
    human_result: Optional[ResultadoInspecaoHumana] = None
    eventos: list[str] = field(default_factory=list)


@dataclass(slots=True)
class MachineJob:
    item: AmostraPeca
    trace: PieceTrace
    result: Optional[ResultadoInspecaoAutomatizada] = None
    stage: int = 0  # 0=entrando, 1=pesagem, 2=aguardando_foto, 3=foto/opencv, 4=decisao/saida
    t: float = 0.0
    dur: float = 0.55
    just_finished_stage: int = -1


@dataclass(slots=True)
class MachineLane:
    idx: int
    jobs: list[MachineJob] = field(default_factory=list)


@dataclass(slots=True)
class HumanPost:
    idx: int
    operador: object
    item: Optional[AmostraPeca] = None
    trace: Optional[PieceTrace] = None
    result: Optional[ResultadoInspecaoHumana] = None
    t: float = 0.0
    dur: float = 0.0
    travelling: Optional[AmostraPeca] = None
    travelling_trace: Optional[PieceTrace] = None
    travel_t: float = 0.0
    travel_dur: float = 1.45
    just_decided: Optional[ResultadoInspecaoHumana] = None
    pausa_recuperacao_pulso: bool = False

    @property
    def livre(self) -> bool:
        return self.item is None and self.travelling is None


@dataclass(slots=True)
class LineOptions:
    intervalo: float = 1.0
    fator_tempo: float = 1.0
    quantidade_maquinas: int = 1
    quantidade_humanos: int = 9


@dataclass(slots=True)
class IndustrialSnapshot:
    elapsed: float
    idx_machine: int
    idx_human: int
    samples_total: int
    machine_queue: list[AmostraPeca]
    human_queue: list[AmostraPeca]
    machine_lanes: list[MachineLane]
    humans: list[HumanPost]
    score_m: ScoreIndustrial
    score_h: ScoreIndustrial
    plc_tags: PlcTags
    plc_visible: PlcTags
    last_sample: Optional[AmostraPeca]
    done: bool
    pieces_by_stage: dict[str, int]
    metrics_partial: dict[str, float | str]


class IndustrialLineEngine:
    """Executa a célula virtual por eventos discretos em tempo simulado."""

    STAGE_NAMES = {
        0: "entrando",
        1: "pesagem",
        2: "aguardando_foto",
        3: "foto_opencv",
        4: "decisao",
    }

    def __init__(self, celula, operadores, samples: list[AmostraPeca], options: LineOptions):
        self.celula = celula
        self.operadores = list(operadores)[: max(1, options.quantidade_humanos)]
        self.samples = list(samples)
        self.options = options

        self.idx_machine = 0
        self.idx_human = 0
        self.feed_machine_s = 0.0
        self.feed_human_s = 0.0

        self.machine_queue: list[AmostraPeca] = []
        self.human_queue: list[AmostraPeca] = []
        self.machine_lanes = [MachineLane(i) for i in range(max(1, options.quantidade_maquinas))]
        self.humans = [HumanPost(i, op) for i, op in enumerate(self.operadores)]

        self.score_m = ScoreIndustrial()
        self.score_h = ScoreIndustrial()
        self.elapsed = 0.0
        self.last_sample: Optional[AmostraPeca] = None
        self.plc = PlcController()

        self._machine_queue_enter_at: dict[str, float] = {}
        self._human_queue_enter_at: dict[str, float] = {}
        self._traces: dict[str, PieceTrace] = {s.id_peca: PieceTrace(sample=s) for s in self.samples}
        self._machine_results: list[ResultadoInspecaoAutomatizada] = []
        self._human_results: list[ResultadoInspecaoHumana] = []
        self._pulse_piece_finalizada = False
        self._last_pause_count: dict[int, int] = {h.idx: 0 for h in self.humans}

        # Telemetria de capacidade/gargalo.
        self._machine_busy_area_s = 0.0
        self._human_busy_area_s = 0.0
        self._machine_queue_area = 0.0
        self._human_queue_area = 0.0
        self._wip_area = 0.0

    def set_speed(self, factor: float) -> None:
        self.options.fator_tempo = max(0.5, min(8.0, float(factor)))

    def speed_up(self) -> None:
        values = [0.5, 1.0, 2.0, 4.0, 8.0]
        cur = self.options.fator_tempo
        for v in values:
            if v > cur:
                self.options.fator_tempo = v
                return
        self.options.fator_tempo = values[-1]

    def slow_down(self) -> None:
        values = [0.5, 1.0, 2.0, 4.0, 8.0]
        cur = self.options.fator_tempo
        for v in reversed(values):
            if v < cur:
                self.options.fator_tempo = v
                return
        self.options.fator_tempo = values[0]

    def step(self, dt_wall: float) -> IndustrialSnapshot:
        dt = max(0.0, dt_wall) * self.options.fator_tempo
        self._pulse_piece_finalizada = False
        self.elapsed += dt
        self._clear_step_flags()
        self._accumulate_capacity(dt)
        self._update_machine(dt)
        self._update_humans(dt)
        raw = self._collect_plc_tags()
        visible = self.plc.update(raw, dt)
        return self.snapshot(visible)

    def snapshot(self, visible: Optional[PlcTags] = None) -> IndustrialSnapshot:
        return IndustrialSnapshot(
            elapsed=self.elapsed,
            idx_machine=self.idx_machine,
            idx_human=self.idx_human,
            samples_total=len(self.samples),
            machine_queue=self.machine_queue,
            human_queue=self.human_queue,
            machine_lanes=self.machine_lanes,
            humans=self.humans,
            score_m=self.score_m,
            score_h=self.score_h,
            plc_tags=self.plc.tags,
            plc_visible=visible or self.plc.visible,
            last_sample=self.last_sample,
            done=self.done(),
            pieces_by_stage=self._pieces_by_stage(),
            metrics_partial=self.partial_metrics(),
        )

    def done(self) -> bool:
        if not self.samples:
            return True
        return (
            self.idx_machine >= len(self.samples)
            and self.idx_human >= len(self.samples)
            and not self.machine_queue
            and not self.human_queue
            and all(not lane.jobs for lane in self.machine_lanes)
            and all(h.livre for h in self.humans)
        )

    def run_until_done(self, dt_wall: float = 0.05, max_steps: int = 1_000_000) -> IndustrialSnapshot:
        snap = self.snapshot()
        steps = 0
        while not self.done() and steps < max_steps:
            snap = self.step(dt_wall)
            steps += 1
        return snap

    def machine_results(self) -> list[ResultadoInspecaoAutomatizada]:
        return list(self._machine_results)

    def human_results(self) -> list[ResultadoInspecaoHumana]:
        return list(self._human_results)

    def traces(self) -> list[PieceTrace]:
        return [self._traces[s.id_peca] for s in self.samples]

    def comparative_rows(self) -> list[LinhaResultadoComparativo]:
        rows: list[LinhaResultadoComparativo] = []
        for sample in self.samples:
            trace = self._traces[sample.id_peca]
            if trace.machine_result is None or trace.human_result is None:
                continue
            auto = trace.machine_result
            human = trace.human_result
            correta = DecisaoInspecao.APROVADA if sample.classe_esperada == ClasseReal.CONFORME else DecisaoInspecao.REPROVADA
            rows.append(
                LinhaResultadoComparativo(
                    id_peca=sample.id_peca,
                    classe_real=sample.classe_esperada.value,
                    tipo_defeito=sample.tipo_defeito.value,
                    massa_g=auto.resultado_massa.massa_g,
                    decisao_maquina=auto.decisao.value,
                    decisao_humana_media=human.decisao.value,
                    tempo_maquina_s=auto.tempo_total_s,
                    tempo_humano_medio_s=human.tempo_total_s,
                    score_anomalia=auto.resultado_visao.score_anomalia,
                    score_confianca_maquina=auto.resultado_visao.score_confianca,
                    maquina_acertou=auto.decisao == correta,
                    humanos_acertaram_media=human.decisao == correta,
                    motivo_reprovacao_maquina=auto.motivo_reprovacao,
                    decisao_fisica=auto.decisao_fisica,
                    decisao_visual=auto.decisao_visual,
                    decisao_logica=auto.decisao_logica,
                )
            )
        return rows

    def partial_metrics(self) -> dict[str, float | str]:
        elapsed = max(self.elapsed, 1e-6)
        lanes = max(1, len(self.machine_lanes))
        humans = max(1, len(self.humans))
        util_m = self._machine_busy_area_s / (elapsed * lanes)
        util_h = self._human_busy_area_s / (elapsed * humans)
        wip_medio = self._wip_area / elapsed
        fila_medio = (self._machine_queue_area + self._human_queue_area) / elapsed
        gargalo = "maquina" if self._machine_queue_area >= self._human_queue_area else "humanos"
        return {
            "utilizacao_maquina": max(0.0, min(1.0, util_m)),
            "utilizacao_humanos": max(0.0, min(1.0, util_h)),
            "ociosidade": max(0.0, min(1.0, 1.0 - max(util_m, util_h))),
            "wip_medio": wip_medio,
            "tempo_medio_fila": fila_medio,
            "gargalo_principal": gargalo,
        }

    def _clear_step_flags(self) -> None:
        for lane in self.machine_lanes:
            for job in lane.jobs:
                job.just_finished_stage = -1
        for post in self.humans:
            post.just_decided = None
            post.pausa_recuperacao_pulso = False

    def _accumulate_capacity(self, dt: float) -> None:
        active_machine = sum(len(lane.jobs) for lane in self.machine_lanes)
        active_humans = sum(1 for h in self.humans if (h.travelling is not None) or (h.item is not None))
        in_system = (
            len(self.machine_queue)
            + len(self.human_queue)
            + active_machine
            + active_humans
            + max(0, len(self.samples) - max(self.idx_machine, self.idx_human))
        )
        self._machine_busy_area_s += min(active_machine, len(self.machine_lanes)) * dt
        self._human_busy_area_s += min(active_humans, len(self.humans)) * dt
        self._machine_queue_area += len(self.machine_queue) * dt
        self._human_queue_area += len(self.human_queue) * dt
        self._wip_area += in_system * dt

    def _update_machine(self, dt: float) -> None:
        self.feed_machine_s += dt
        while self.idx_machine < len(self.samples) and self.feed_machine_s >= self.options.intervalo:
            sample = self.samples[self.idx_machine]
            self.idx_machine += 1
            self.feed_machine_s -= self.options.intervalo
            self.machine_queue.append(sample)
            self._machine_queue_enter_at[sample.id_peca] = self.elapsed
            self._traces[sample.id_peca].eventos.append(f"{self.elapsed:.3f}s: entrou_fila_maquina")
            self.last_sample = sample

        for lane in self.machine_lanes:
            if self.machine_queue and self._lane_can_accept(lane):
                sample = self.machine_queue.pop(0)
                trace = self._traces[sample.id_peca]
                entered = self._machine_queue_enter_at.pop(sample.id_peca, self.elapsed)
                trace.machine_queue_s += max(0.0, self.elapsed - entered)
                trace.eventos.append(f"{self.elapsed:.3f}s: iniciou_esteira_m{lane.idx}")
                lane.jobs.append(MachineJob(item=sample, trace=trace))

            for job in list(lane.jobs):
                job.t += dt
                if job.t < job.dur:
                    continue

                job.just_finished_stage = job.stage
                if job.stage == 0:
                    job.stage, job.t, job.dur = 1, 0.0, 0.50
                elif job.stage == 1:
                    job.stage, job.t, job.dur = 2, 0.0, 0.55
                elif job.stage == 2:
                    job.stage, job.t, job.dur = 3, 0.0, 0.30
                elif job.stage == 3:
                    job.result = self.celula.processar(job.item)
                    job.trace.machine_result = job.result
                    job.trace.eventos.extend(job.result.eventos)
                    extra = max(0.0, job.result.resultado_visao.tempo_processamento_s - 0.30)
                    job.stage, job.t, job.dur = 4, 0.0, 0.60 + extra
                else:
                    if job.result:
                        self.score_m.add(job.item.classe_esperada, job.result.decisao, job.result.tempo_total_s)
                        self._machine_results.append(job.result)
                        job.trace.eventos.append(f"{self.elapsed:.3f}s: peca_finalizada_maquina")
                    self._pulse_piece_finalizada = True
                    lane.jobs.remove(job)

    @staticmethod
    def _lane_can_accept(lane: MachineLane) -> bool:
        return all(job.stage >= 2 for job in lane.jobs) and len(lane.jobs) < 4

    def _human_dispatch_order(self) -> list[HumanPost]:
        return sorted(self.humans, key=lambda h: (h.idx // 3, -(h.idx % 3)))

    def _update_humans(self, dt: float) -> None:
        self.feed_human_s += dt
        while self.idx_human < len(self.samples) and self.feed_human_s >= self.options.intervalo:
            sample = self.samples[self.idx_human]
            self.idx_human += 1
            self.feed_human_s -= self.options.intervalo
            self.human_queue.append(sample)
            self._human_queue_enter_at[sample.id_peca] = self.elapsed
            self._traces[sample.id_peca].eventos.append(f"{self.elapsed:.3f}s: entrou_fila_humana")
            self.last_sample = sample

        for post in self._human_dispatch_order():
            if post.livre and self.human_queue:
                sample = self.human_queue.pop(0)
                trace = self._traces[sample.id_peca]
                entered = self._human_queue_enter_at.pop(sample.id_peca, self.elapsed)
                trace.human_queue_s += max(0.0, self.elapsed - entered)
                post.travelling = sample
                post.travelling_trace = trace
                post.travel_t = 0.0
                row, col = divmod(post.idx, 3)
                post.travel_dur = max(0.55, 0.58 + (2 - col) * 0.46 + row * 0.35)
            elif post.travelling is not None:
                post.travel_t += dt
                if post.travel_t >= post.travel_dur:
                    sample = post.travelling
                    trace = post.travelling_trace
                    res = post.operador.inspecionar(sample)
                    post.item = sample
                    post.trace = trace
                    post.result = res
                    post.t = 0.0
                    post.dur = max(0.25, res.tempo_total_s)
                    post.travelling = None
                    post.travelling_trace = None
                    if trace is not None:
                        trace.eventos.append(f"{self.elapsed:.3f}s: iniciou_analise_h{post.idx + 1}")
            elif post.item is not None and post.result is not None:
                post.t += dt
                if post.t >= post.dur:
                    self.score_h.add(post.item.classe_esperada, post.result.decisao, post.result.tempo_total_s)
                    self._human_results.append(post.result)
                    if post.trace is not None:
                        post.trace.human_result = post.result
                        post.trace.eventos.append(f"{self.elapsed:.3f}s: peca_finalizada_h{post.idx + 1}")
                    post.just_decided = post.result
                    post.item = None
                    post.trace = None
                    post.result = None
                    post.t = post.dur = 0.0
            elif post.livre and hasattr(post.operador, "recuperar"):
                before = getattr(getattr(post.operador, "estado", object()), "pausas_recuperacao", 0)
                post.operador.recuperar(dt)
                after = getattr(getattr(post.operador, "estado", object()), "pausas_recuperacao", 0)
                if int(after) > int(before):
                    post.pausa_recuperacao_pulso = True

    def _collect_plc_tags(self) -> PlcTags:
        lane0 = self.machine_lanes[0] if self.machine_lanes else MachineLane(0)
        job0 = lane0.jobs[0] if lane0.jobs else None
        post0 = self._human_dispatch_order()[0] if self.humans else None

        mass_ok = bool(job0 and job0.result and job0.result.resultado_massa.massa_ok)
        mass_ng = bool(job0 and job0.result and (not job0.result.resultado_massa.massa_ok))
        vision_done = bool(job0 and job0.result is not None)
        vision_ok = bool(job0 and job0.result and job0.result.tags_relevantes.get("VISION_OK", False))
        vision_ng = bool(job0 and job0.result and job0.result.tags_relevantes.get("VISION_NG", False))
        falha_visao = bool(job0 and job0.result and job0.result.tags_relevantes.get("FALHA_VISAO", False))
        reject = bool(job0 and job0.result and job0.result.decisao == DecisaoInspecao.REPROVADA)

        human_dec = bool(post0 and post0.just_decided is not None)
        human_ok = bool(post0 and post0.just_decided and post0.just_decided.decisao == DecisaoInspecao.APROVADA)
        human_fadiga = self._human_fadiga_alta(post0)

        return PlcTags(
            S_ENTRADA=bool(self.machine_queue),
            S_PESO_POS=bool(job0 and job0.stage == 1),
            T_PESAGEM_DN=bool(job0 and job0.just_finished_stage == 1),
            MASSA_OK=mass_ok,
            MASSA_NG=mass_ng,
            Q_MOTOR=bool(self.machine_queue or any(l.jobs for l in self.machine_lanes)),
            Q_CAMERA_TRIGGER=bool(job0 and job0.stage == 3),
            VISION_BUSY=bool(job0 and job0.stage == 3 and job0.result is None),
            VISION_DONE=vision_done,
            VISION_OK=vision_ok,
            VISION_NG=vision_ng,
            Q_REJEITA=reject,
            Q_APROVA=bool(job0 and job0.result and job0.result.decisao == DecisaoInspecao.APROVADA),
            FALHA_VISAO=falha_visao,
            PECA_FINALIZADA=self._pulse_piece_finalizada,
            H_FILA_HUMANA=bool(self.human_queue),
            H_POSTO_LIVRE=bool(post0 and post0.livre),
            H_POSTO_OCUPADO=bool(post0 and post0.item is not None),
            H_PECA_CHEGANDO=bool(post0 and post0.travelling is not None),
            H_ANALISANDO=bool(post0 and post0.item is not None),
            H_DECISAO=human_dec,
            H_DECISAO_OK=human_ok,
            H_DECISAO_NG=human_dec and (not human_ok),
            H_FADIGA_ALTA=human_fadiga,
            H_PAUSA_RECUPERACAO=bool(post0 and post0.pausa_recuperacao_pulso),
        )

    @staticmethod
    def _human_fadiga_alta(post: Optional[HumanPost]) -> bool:
        if post is None:
            return False
        if post.result is not None and post.result.fadiga >= 0.75:
            return True
        estado = getattr(post.operador, "estado", None)
        fadiga = getattr(estado, "fadiga", 0.0)
        return float(fadiga) >= 0.75

    def _pieces_by_stage(self) -> dict[str, int]:
        out = {
            "aguardando": len(self.samples) - max(self.idx_machine, self.idx_human),
            "fila_maquina": len(self.machine_queue),
            "fila_humana": len(self.human_queue),
            "em_humano": sum(1 for h in self.humans if (h.item is not None) or (h.travelling is not None)),
            "finalizada_maquina": len(self._machine_results),
            "finalizada_humano": len(self._human_results),
        }
        for stage in self.STAGE_NAMES.values():
            out[stage] = 0
        for lane in self.machine_lanes:
            for job in lane.jobs:
                out[self.STAGE_NAMES.get(job.stage, "desconhecido")] += 1
        return out
