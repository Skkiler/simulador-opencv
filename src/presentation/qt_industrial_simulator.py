"""Interface Qt para simulação industrial OpenCV vs bancada humana.

Esta interface substitui a tela Pygame. Ela usa QWidget/QPainter para desenho
vetorial, QTimer para ciclo temporal e um modelo de estado explícito para a
esteira automatizada, bancada humana e diagrama Ladder/CLP.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Optional

from src.application.factory import montar_simulacao
from src.application.bootstrap import bootstrap_config, default_paths, ensure_presentation_ready, needs_first_run_setup
from src.domain.entities import AmostraPeca, ResultadoInspecaoAutomatizada, ResultadoInspecaoHumana
from src.domain.enums import ClasseReal, DecisaoInspecao, StatusHumano
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor
from src.simulation.industrial_line_engine import IndustrialLineEngine, LineOptions
from src.simulation.plc_controller import PlcTags

try:  # import tardio amigável quando o ambiente ainda não instalou PySide6
    from PySide6.QtCore import Qt, QRect, QRectF, QPointF, QTimer
    from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPen, QPixmap
    from PySide6.QtWidgets import QApplication, QWidget
except Exception as exc:  # pragma: no cover - depende do ambiente gráfico
    _QT_IMPORT_ERROR = exc
    QApplication = None  # type: ignore
else:  # pragma: no cover - variável apenas de proteção
    _QT_IMPORT_ERROR = None


LOGICAL_W = 1600
LOGICAL_H = 900
FPS_MS = 16

# Paleta arcade/industrial para alto contraste em projetor.
BLACK = QColor(4, 5, 8)
GRID = QColor(17, 24, 34)
PANEL = QColor(24, 32, 45)
PANEL_DARK = QColor(14, 19, 29)
TRACK = QColor(60, 71, 84)
TRACK_DARK = QColor(35, 43, 53)
WHITE = QColor(238, 243, 252)
MUTED = QColor(142, 154, 176)
BLUE = QColor(70, 160, 255)
PURPLE = QColor(176, 110, 255)
GREEN = QColor(49, 220, 116)
YELLOW = QColor(246, 212, 84)
ORANGE = QColor(246, 145, 80)
RED = QColor(234, 55, 76)
CYAN = QColor(63, 225, 225)
GREY = QColor(155, 162, 176)


@dataclass(slots=True)
class Score:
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
class Options:
    pecas: int = 180
    humanos: int = 9
    maquinas: int = 2
    dificuldade: str = "medio"
    competencia: str = "alta"
    intervalo: float = 1.0
    fator_tempo: float = 1.0
    gerar_catalogo: bool = False
    taxa_defeito: float = 0.28
    visual: str = "processo"  # processo | ladder


@dataclass(slots=True)
class Button:
    rect: QRect
    label: str
    action: Callable[[], None]
    color: QColor = field(default_factory=lambda: BLUE)


@dataclass(slots=True)
class MachineJob:
    item: AmostraPeca
    image: Optional[QImage] = None
    result: Optional[ResultadoInspecaoAutomatizada] = None
    stage: int = 0  # 0=alimentador, 1=peso, 2=transporte foto, 3=foto/opencv, 4=saida
    t: float = 0.0
    dur: float = 0.55
    path_progress: float = 0.0


@dataclass(slots=True)
class MachineLane:
    idx: int
    jobs: list[MachineJob] = field(default_factory=list)


@dataclass(slots=True)
class HumanPost:
    idx: int
    operador: object
    item: Optional[AmostraPeca] = None
    image: Optional[QImage] = None
    result: Optional[ResultadoInspecaoHumana] = None
    t: float = 0.0
    dur: float = 0.0
    travelling: Optional[AmostraPeca] = None
    travel_t: float = 0.0
    travel_dur: float = 1.45

    @property
    def livre(self) -> bool:
        return self.item is None and self.travelling is None


@dataclass(slots=True)
class PlcSignals:
    feed_ready: bool = False
    motor_main: bool = False
    machine_queue_waiting: bool = False
    machine_lane_free: bool = False
    machine_transport: bool = False
    sensor_peso: bool = False
    peso_ok: bool = False
    camera_start: bool = False
    opencv_busy: bool = False
    opencv_done: bool = False
    decision_ok: bool = False
    reject_gate: bool = False
    human_feed: bool = False
    human_queue_waiting: bool = False
    human_post_free: bool = False
    human_arrived: bool = False
    human_busy: bool = False
    human_decision: bool = False
    human_approve: bool = False
    human_reject: bool = False


class IndustrialQtSim(QWidget):  # type: ignore[misc]
    """Widget principal com renderização Qt vetorial."""

    def __init__(self, dataset: Path, config: ConfiguracaoSimulacao):
        super().__init__()
        self.setWindowTitle("A3 Industrial // Qt + OpenCV Real")
        self.setMinimumSize(1120, 630)
        self.resize(LOGICAL_W, LOGICAL_H)
        self.setMouseTracking(True)
        self.dataset = Path(dataset)
        self.config = config
        self.options = Options(
            pecas=max(40, config.limite_amostras),
            humanos=max(1, min(9, config.quantidade_humanos)),
            maquinas=max(1, min(3, config.quantidade_esteiras_maquina)),
            fator_tempo=float(getattr(config, "fator_tempo", 1.0)),
        )
        self.presentation_order = ["roteiro", "literatura", "celula", "sinais", "opencv_slide", "humano_slide"]
        self.bootstrap_messages: list[str] = []
        self.bootstrap_done = False
        self.bootstrap_needed = needs_first_run_setup(default_paths()) or (bool(str(getattr(config, "perfil_visual_path", "")).strip()) and not Path(str(getattr(config, "perfil_visual_path", ""))).is_file())
        self.state = "preparando" if self.bootstrap_needed else "roteiro"
        self.menu_idx = 0
        self.buttons: list[Button] = []
        self.engine = None
        self.repo = None
        self.samples: list[AmostraPeca] = []
        self.idx_machine = 0
        self.idx_human = 0
        self.feed_machine_s = 0.0
        self.feed_human_s = 0.0
        self.machine_queue: list[AmostraPeca] = []
        self.human_queue: list[AmostraPeca] = []
        self.machine_lanes: list[MachineLane] = []
        self.humans: list[HumanPost] = []
        self.score_m = Score()
        self.score_h = Score()
        self.elapsed = 0.0
        self.paused = False
        self.last_image: Optional[QImage] = None
        self.last_name = "---"
        self.plc = PlcSignals()
        self.signal_hold: dict[str, float] = {}
        self.final_lines: list[str] = []
        self.line_engine: IndustrialLineEngine | None = None
        self.snapshot = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(FPS_MS)
        if self.bootstrap_needed:
            QTimer.singleShot(350, self._run_first_time_setup)

    # ------------------------------------------------------------------
    # Controle temporal e eventos
    # ------------------------------------------------------------------
    def _tick(self) -> None:
        dt = FPS_MS / 1000.0
        if self.state in {"processo", "mapa", "pipeline", "ladder"} and not self.paused:
            self.update_sim(dt)
        self.update()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - assinatura Qt
        key = event.key()
        if key == Qt.Key_F11:
            self._toggle_fullscreen()
        elif key == Qt.Key_Escape:
            if self.state in {"processo", "mapa", "pipeline", "ladder"}:
                self.state = "menu"
            else:
                self.close()
        elif self.state in self.presentation_order and key in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self._advance_presentation()
        elif self.state in self.presentation_order and key in (Qt.Key_Backspace, Qt.Key_Left, Qt.Key_A):
            self._previous_presentation()
        elif key == Qt.Key_Space:
            if self.state in {"processo", "mapa", "pipeline", "ladder"}:
                self.paused = not self.paused
            elif self.state == "briefing":
                self.start()
        elif key in (Qt.Key_Return, Qt.Key_Enter):
            if self.state == "menu":
                self.state = "briefing"
            elif self.state == "briefing":
                self.start()
            elif self.state == "final":
                self.state = "menu"
        elif key == Qt.Key_R:
            self.state = "menu"
        elif key == Qt.Key_L and self.state in {"processo", "mapa", "pipeline", "ladder"}:
            self.state = "ladder" if self.state == "processo" else "processo"
        elif key == Qt.Key_Tab and self.state in {"processo", "mapa", "pipeline", "ladder"}:
            ordem = ["processo", "mapa", "pipeline", "ladder"]
            self.state = ordem[(ordem.index(self.state) + 1) % len(ordem)]
        elif key in (Qt.Key_Plus, Qt.Key_Equal) and self.state in {"processo", "mapa", "pipeline", "ladder"}:
            if self.line_engine:
                self.line_engine.speed_up(); self.options.fator_tempo = self.line_engine.options.fator_tempo
        elif key in (Qt.Key_Minus, Qt.Key_Underscore) and self.state in {"processo", "mapa", "pipeline", "ladder"}:
            if self.line_engine:
                self.line_engine.slow_down(); self.options.fator_tempo = self.line_engine.options.fator_tempo
        elif self.state == "menu":
            if key in (Qt.Key_Up, Qt.Key_W):
                self.menu_idx = (self.menu_idx - 1) % 9
            elif key in (Qt.Key_Down, Qt.Key_S):
                self.menu_idx = (self.menu_idx + 1) % 9
            elif key in (Qt.Key_Left, Qt.Key_A):
                self.adjust(-1)
            elif key in (Qt.Key_Right, Qt.Key_D):
                self.adjust(1)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - assinatura Qt
        pos = event.position().toPoint()
        for button in self.buttons:
            if button.rect.contains(pos):
                button.action()
                return

    def _run_first_time_setup(self) -> None:
        """Executa preparação inicial dentro da interface do executável.

        A janela já está aberta quando este método roda; assim, em build sem
        console o usuário vê uma tela de preparação em vez de interpretar o
        aplicativo como travado. A rotina é idempotente e só treina novamente
        quando o catálogo/perfil padrão não existem.
        """
        if self.bootstrap_done:
            return
        self.bootstrap_done = True
        self.bootstrap_messages.clear()

        def progress(msg: str) -> None:
            self.bootstrap_messages.append(msg)
            self.repaint()

        try:
            result = ensure_presentation_ready(self.config, total_catalogo=500, variantes=1, taxa_defeito=0.28, progress=progress)
            self.dataset = Path(result.catalogo)
            self.config = bootstrap_config(self.config, result)
            self.options.pecas = min(500, max(40, result.total_catalogo or 500))
            progress("Pronto. Abrindo roteiro da apresentação.")
        except Exception as exc:
            progress(f"Falha na preparação inicial: {exc}")
            progress("A apresentação continuará com o dataset configurado, se disponível.")
        self.state = "roteiro"

    def _toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def adjust(self, delta: int) -> None:
        i = self.menu_idx
        if i == 0:
            self.options.pecas = max(40, min(2000, self.options.pecas + delta * 40))
        elif i == 1:
            self.options.humanos = max(1, min(9, self.options.humanos + delta))
        elif i == 2:
            self.options.maquinas = max(1, min(3, self.options.maquinas + delta))
        elif i == 3:
            vals = ["facil", "medio", "dificil"]
            self.options.dificuldade = vals[(vals.index(self.options.dificuldade) + delta) % len(vals)]
        elif i == 4:
            vals = ["media", "alta", "elite"]
            self.options.competencia = vals[(vals.index(self.options.competencia) + delta) % len(vals)]
        elif i == 5:
            self.options.intervalo = max(0.35, min(2.5, round(self.options.intervalo + delta * 0.1, 2)))
        elif i == 6:
            vals = [0.5, 1.0, 2.0, 4.0, 8.0]
            idx = vals.index(self.options.fator_tempo) if self.options.fator_tempo in vals else 0
            self.options.fator_tempo = vals[(idx + delta) % len(vals)]
        elif i == 7:
            self.options.taxa_defeito = max(0.0, min(0.80, round(self.options.taxa_defeito + delta * 0.05, 2)))
        elif i == 8:
            self.options.gerar_catalogo = not self.options.gerar_catalogo

    def start(self) -> None:
        dataset = self.dataset
        if self.options.gerar_catalogo:
            destino = Path("data/processed/catalogo_qt")
            try:
                MVTecDatasetPreprocessor(self.config.semente).regenerar_catalogo_simulacao(
                    dataset,
                    destino,
                    total=self.options.pecas,
                    variantes_por_real=1,
                    taxa_defeito_sintetico=self.options.taxa_defeito,
                    limpar_aug=False,
                )
                dataset = destino
            except Exception:
                # Mantém dataset original se a geração local falhar.
                pass
        cfg = ConfiguracaoSimulacao(
            semente=self.config.semente,
            limite_amostras=self.options.pecas,
            dificuldade=self.options.dificuldade,
            competencia_humana=self.options.competencia,
            quantidade_humanos=self.options.humanos,
            quantidade_esteiras_maquina=self.options.maquinas,
            fator_tempo=self.options.fator_tempo,
            perfil_visual_path=getattr(self.config, "perfil_visual_path", ""),
            massa=self.config.massa,
            tempos_maquina=self.config.tempos_maquina,
        )
        self.engine, self.repo, _ = montar_simulacao(dataset, cfg)
        base_samples = self.repo.listar_amostras(None)
        self.samples = self._expand_samples(base_samples, self.options.pecas)
        self.idx_machine = 0
        self.idx_human = 0
        self.feed_machine_s = 0.0
        self.feed_human_s = 0.0
        self.machine_queue = []
        self.human_queue = []
        self.machine_lanes = [MachineLane(i) for i in range(self.options.maquinas)]
        self.humans = [HumanPost(i, op) for i, op in enumerate(self.engine.operadores[: self.options.humanos])]
        self.score_m = Score()
        self.score_h = Score()
        self.elapsed = 0.0
        self.paused = False
        self.last_image = None
        self.last_name = "---"
        self.plc = PlcSignals()
        self.signal_hold = {}
        self.line_engine = IndustrialLineEngine(
            self.engine.celula,
            self.engine.operadores,
            self.samples,
            LineOptions(
                intervalo=self.options.intervalo,
                fator_tempo=self.options.fator_tempo,
                quantidade_maquinas=self.options.maquinas,
                quantidade_humanos=self.options.humanos,
            ),
        )
        self.snapshot = self.line_engine.snapshot()
        self.state = "processo"

    def _expand_samples(self, base_samples: list[AmostraPeca], target: int) -> list[AmostraPeca]:
        """Garante que simulações longas usem a quantidade solicitada.

        Se o catálogo tiver menos imagens que o número de peças configurado, a
        fila é repetida com identificadores sequenciais. A imagem e o gabarito
        continuam reais/derivados do catálogo; apenas a instância da peça muda.
        """
        if target <= 0:
            return []
        if not base_samples:
            return []
        expanded: list[AmostraPeca] = []
        for i in range(target):
            src = base_samples[i % len(base_samples)]
            expanded.append(replace(src, id_peca=f"{src.id_peca}__seq_{i+1:05d}"))
        return expanded

    def update_sim(self, dt: float) -> None:
        if self.line_engine is None:
            return
        snap = self.line_engine.step(dt)
        self._sync_from_engine(snap)
        if snap.last_sample is not None:
            self._show(snap.last_sample)
        if snap.done:
            self._finish()

    def _sync_from_engine(self, snap) -> None:
        self.snapshot = snap
        self.elapsed = snap.elapsed
        self.idx_machine = snap.idx_machine
        self.idx_human = snap.idx_human
        self.machine_queue = snap.machine_queue
        self.human_queue = snap.human_queue
        self.machine_lanes = snap.machine_lanes
        self.humans = snap.humans
        self.score_m = snap.score_m
        self.score_h = snap.score_h
        self.plc = snap.plc_visible

    def _done(self) -> bool:
        return bool(self.line_engine and self.line_engine.done())

    def _finish(self) -> None:
        self.final_lines = [
            f"Máquina: {self.score_m.sucesso}/{self.score_m.total} ({self.score_m.pct:.1%}) | {self.score_m.ph:.0f} peças/h",
            f"Máquina: aprovado errado {self.score_m.aprovado_errado} | reprovado errado {self.score_m.reprovado_errado}",
            f"Humanos: {self.score_h.sucesso}/{self.score_h.total} ({self.score_h.pct:.1%}) | {self.score_h.ph:.0f} peças/h",
            f"Humanos: aprovado errado {self.score_h.aprovado_errado} | reprovado errado {self.score_h.reprovado_errado}",
            "ENTER ou R retorna ao menu.",
        ]
        self.state = "final"

    # ------------------------------------------------------------------
    # Simulação industrial: delegada a IndustrialLineEngine
    # ------------------------------------------------------------------

    def _show(self, sample: AmostraPeca) -> None:
        self.last_image = _qimage(sample.caminho_imagem)
        self.last_name = sample.id_peca

    # ------------------------------------------------------------------
    # Pintura Qt
    # ------------------------------------------------------------------
    def paintEvent(self, _event) -> None:  # noqa: N802 - assinatura Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.fillRect(self.rect(), BLACK)
        self._draw_grid(painter)
        self.buttons = []
        if self.state == "preparando":
            self._draw_preparing(painter)
        elif self.state in self.presentation_order:
            self._draw_presentation_slide(painter)
        elif self.state == "menu":
            self._draw_menu(painter)
        elif self.state == "briefing":
            self._draw_briefing(painter)
        elif self.state == "ladder":
            self._draw_process(painter)
            self._draw_ladder_overlay(painter)
        elif self.state == "mapa":
            self._draw_process(painter)
            self._draw_signal_map_overlay(painter)
        elif self.state == "pipeline":
            self._draw_process(painter)
            self._draw_pipeline_overlay(painter)
        elif self.state == "final":
            self._draw_final(painter)
        else:
            self._draw_process(painter)
        painter.end()

    def _draw_grid(self, p: QPainter) -> None:
        p.setPen(QPen(GRID, 1))
        step = 96
        for x in range(0, self.width(), step):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), step):
            p.drawLine(0, y, self.width(), y)

    def _font(self, size: int, bold: bool = False) -> QFont:
        font = QFont("Consolas", size)
        font.setBold(bold)
        font.setStyleHint(QFont.Monospace)
        return font

    def _advance_presentation(self) -> None:
        try:
            idx = self.presentation_order.index(self.state)
        except ValueError:
            self.state = "menu"
            return
        if idx >= len(self.presentation_order) - 1:
            self.state = "menu"
        else:
            self.state = self.presentation_order[idx + 1]

    def _previous_presentation(self) -> None:
        try:
            idx = self.presentation_order.index(self.state)
        except ValueError:
            self.state = "literatura"
            return
        if idx <= 0:
            self.state = "literatura"
        else:
            self.state = self.presentation_order[idx - 1]

    def _draw_presentation_slide(self, p: QPainter) -> None:
        if self.state == "roteiro":
            self._draw_route_slide(p)
        elif self.state == "literatura":
            self._draw_literature_slide(p)
        elif self.state == "celula":
            self._draw_cell_slide(p)
        elif self.state == "sinais":
            self._draw_signal_slide(p)
        elif self.state == "opencv_slide":
            self._draw_opencv_slide(p)
        elif self.state == "humano_slide":
            self._draw_human_slide(p)

    def _draw_slide_base(self, p: QPainter, title: str, subtitle: str, accent: QColor) -> QRect:
        panel = _fit_rect(self, 0.08, 0.07, 0.84, 0.82)
        self._panel(p, panel, accent, title)
        self._text(p, QRect(panel.x() + 70, panel.y() + 56, panel.width() - 140, 34), subtitle, WHITE, 16, True, Qt.AlignHCenter)
        try:
            idx = self.presentation_order.index(self.state) + 1
        except ValueError:
            idx = 1
        self._text(p, QRect(panel.right() - 190, panel.y() + 16, 150, 22), f"{idx}/{len(self.presentation_order)}", accent, 12, True, Qt.AlignRight)
        self._button(p, QRect(panel.right() - 210, panel.bottom() - 68, 160, 40), "PRÓXIMO", self._advance_presentation, GREEN)
        self._button(p, QRect(panel.x() + 50, panel.bottom() - 68, 160, 40), "VOLTAR", self._previous_presentation, GREY)
        self._button(p, QRect(panel.center().x() - 80, panel.bottom() - 68, 160, 40), "MENU", lambda: setattr(self, "state", "menu"), BLUE)
        self._text(p, QRect(panel.x(), panel.bottom() - 22, panel.width(), 18), "ENTER/ESPAÇO avança · BACKSPACE volta · F11 tela cheia · apresentação sugerida: 3–4 min + simulação", MUTED, 10, False, Qt.AlignHCenter)
        return panel

    def _draw_preparing(self, p: QPainter) -> None:
        panel = _fit_rect(self, 0.20, 0.22, 0.60, 0.52)
        self._panel(p, panel, CYAN, "PREPARANDO PRIMEIRA EXECUÇÃO")
        self._text(p, QRect(panel.x() + 70, panel.y() + 70, panel.width() - 140, 56), "Gerando catálogo padrão com 500 peças e treinando o perfil OpenCV supervisionado.", WHITE, 15, True, Qt.AlignHCenter | Qt.TextWordWrap)
        self._text(p, QRect(panel.x() + 80, panel.y() + 145, panel.width() - 160, 46), "Isso acontece apenas quando o executável ainda não encontrou catálogo/perfil calibrado. Na próxima abertura, a etapa é ignorada.", MUTED, 11, False, Qt.AlignHCenter | Qt.TextWordWrap)
        y = panel.y() + 220
        for msg in self.bootstrap_messages[-6:]:
            self._text(p, QRect(panel.x() + 70, y, panel.width() - 140, 24), f"> {msg}", GREEN if "Pronto" in msg else WHITE, 10, False, Qt.AlignLeft)
            y += 28

    def _draw_route_slide(self, p: QPainter) -> None:
        panel = self._draw_slide_base(p, "ROTEIRO // 5 MINUTOS", "o simulador também funciona como apresentação guiada", CYAN)
        blocks = [
            ("1. Problema", "Inspeção multicritério: massa, geometria e superfície precisam concordar."),
            ("2. Célula", "Esteira com pesagem, câmera, OpenCV, CLP virtual e rejeição."),
            ("3. Controle", "Tags e Ladder mostram a sequência industrial da decisão."),
            ("4. Visão", "OpenCV mede forma/furo e usa repertório supervisionado do metal_nut."),
            ("5. Comparação", "A simulação final compara máquina e bancada humana na mesma fila."),
        ]
        x = panel.x() + 90
        y = panel.y() + 135
        for i, (title, text) in enumerate(blocks):
            r = QRect(x, y + i * 74, panel.width() - 180, 52)
            p.fillRect(r, PANEL_DARK)
            p.setPen(QPen(CYAN if i % 2 == 0 else BLUE, 2)); p.drawRect(r)
            self._text(p, QRect(r.x() + 22, r.y() + 8, 180, 22), title, YELLOW, 12, True, Qt.AlignLeft)
            self._text(p, QRect(r.x() + 205, r.y() + 8, r.width() - 230, 34), text, WHITE, 12, False, Qt.AlignLeft | Qt.TextWordWrap)
        self._text(p, QRect(panel.x()+90, panel.bottom()-128, panel.width()-180, 38), "Sugestão de fala: use os slides para explicar a lógica e reserve a maior parte da atenção para a simulação final.", MUTED, 11, False, Qt.AlignHCenter | Qt.TextWordWrap)

    def _draw_literature_slide(self, p: QPainter) -> None:
        panel = self._draw_slide_base(p, "01 // POR QUE AUTOMATIZAR?", "inspeção repetitiva precisa ser rápida, rastreável e constante", BLUE)
        cards = [
            ("CRITÉRIO MULTICRITÉRIO", "A peça é aprovada apenas se massa, geometria e integridade visual forem compatíveis."),
            ("RISCO INDUSTRIAL", "Uma peça defeituosa liberada gera retrabalho, falha de montagem ou custo de qualidade."),
            ("VISÃO INDUSTRIAL", "Câmera + iluminação + processamento extraem presença, dimensões, furo, contorno e anomalias."),
            ("HUMANO MODELADO", "O operador é tratado como competente, mas com tempo, dúvida e fadiga variáveis."),
        ]
        x0 = panel.x() + 70
        y0 = panel.y() + 130
        w = (panel.width() - 170) // 2
        h = 114
        for i, (titulo, texto) in enumerate(cards):
            x = x0 + (i % 2) * (w + 30)
            y = y0 + (i // 2) * (h + 34)
            r = QRect(x, y, w, h)
            p.fillRect(r, PANEL_DARK)
            p.setPen(QPen(BLUE if i % 2 == 0 else CYAN, 2)); p.drawRect(r)
            self._text(p, QRect(x + 18, y + 14, w - 36, 24), titulo, YELLOW, 12, True, Qt.AlignLeft)
            self._text(p, QRect(x + 18, y + 46, w - 36, 54), texto, WHITE, 11, False, Qt.AlignLeft | Qt.TextWordWrap)
        self._text(p, QRect(panel.x() + 90, panel.y() + 448, panel.width() - 180, 54), "Mensagem-chave: a simulação não prova uma fábrica real; ela demonstra uma arquitetura automatizada rastreável para tomada de decisão.", CYAN, 13, True, Qt.AlignHCenter | Qt.TextWordWrap)

    def _draw_cell_slide(self, p: QPainter) -> None:
        panel = self._draw_slide_base(p, "02 // CÉLULA PROPOSTA", "fluxo físico: transportar, medir, fotografar, decidir e separar", GREEN)
        y = panel.y() + 245
        xs = [panel.x() + 140, panel.x() + 365, panel.x() + 590, panel.x() + 815, panel.x() + 1040]
        labels = [("ENTRADA", "sensor detecta"), ("PESAGEM", "massa_ok"), ("CÂMERA", "captura"), ("OPENCV", "visao_ok"), ("SAÍDA", "aprova/rejeita")]
        for i in range(len(xs)-1):
            self._draw_track_h(p, xs[i] + 76, y, xs[i+1] - 76, GREEN, direction=1)
        for i, (x, (a, b)) in enumerate(zip(xs, labels)):
            box = QRect(x - 72, y - 62, 144, 124)
            p.fillRect(box, PANEL_DARK); p.setPen(QPen(GREEN, 2)); p.drawRect(box)
            if i == 0:
                self._piece(p, x - 13, y - 13, True, 26)
            elif i == 1:
                self._text(p, QRect(x-42, y-18, 84, 30), "12.0g", CYAN, 12, True, Qt.AlignHCenter)
            elif i == 2:
                p.drawRect(QRect(x-28, y-22, 56, 44)); self._piece(p, x-10, y-6, True, 20)
            elif i == 3:
                p.drawEllipse(QRect(x-30, y-30, 60, 60)); p.drawEllipse(QRect(x-11, y-11, 22, 22))
            else:
                self._text(p, QRect(x-42, y-15, 84, 30), "OK/NG", GREEN, 12, True, Qt.AlignHCenter)
            self._text(p, QRect(x - 68, y + 32, 136, 22), a, WHITE, 11, True, Qt.AlignHCenter)
            self._text(p, QRect(x - 68, y + 55, 136, 20), b, MUTED, 9, False, Qt.AlignHCenter)
        self._text(p, QRect(panel.x() + 110, panel.y() + 425, panel.width() - 220, 60), "Regra final: aprovada = massa_ok AND geometria_ok AND integridade_ok. Qualquer falha aciona rejeição e fica registrada no relatório.", WHITE, 13, False, Qt.AlignHCenter | Qt.TextWordWrap)

    def _draw_signal_slide(self, p: QPainter) -> None:
        panel = self._draw_slide_base(p, "03 // CLP E LADDER", "o Ladder é a linguagem visual dos sinais da célula", PURPLE)
        left = QRect(panel.x() + 80, panel.y() + 125, panel.width()//2 - 115, 410)
        right = QRect(panel.center().x() + 35, panel.y() + 125, panel.width()//2 - 115, 410)
        self._panel(p, left, BLUE, "CLP AUTOMAÇÃO")
        self._panel(p, right, PURPLE, "CLP BANCADA HUMANA")
        auto = [("S_ENTRADA", "peça chegou"), ("S_PESO_POS", "parou na balança"), ("T_PESAGEM_DN", "tempo estabilizado"), ("MASSA_OK / NG", "critério físico"), ("VISION_BUSY/DONE", "OpenCV em execução"), ("Q_APROVA / Q_REJEITA", "saída lógica")]
        human = [("H_FILA_HUMANA", "peça aguardando"), ("H_POSTO_LIVRE", "operador disponível"), ("H_ANALISANDO", "inspeção manual"), ("H_DECISAO", "botão virtual"), ("H_DECISAO_OK/NG", "resultado humano"), ("H_FADIGA_ALTA", "estado operacional")]
        for i, (name, desc) in enumerate(auto):
            y = left.y()+64+i*52
            self._text(p, QRect(left.x()+38, y, 190, 22), name, GREEN if i in (0,4,5) else WHITE, 12, True, Qt.AlignLeft)
            self._text(p, QRect(left.x()+230, y, left.width()-260, 22), desc, MUTED, 10, False, Qt.AlignLeft)
        for i, (name, desc) in enumerate(human):
            y = right.y()+64+i*52
            self._text(p, QRect(right.x()+38, y, 210, 22), name, GREEN if i in (1,2,4) else WHITE, 12, True, Qt.AlignLeft)
            self._text(p, QRect(right.x()+250, y, right.width()-280, 22), desc, MUTED, 10, False, Qt.AlignLeft)
        self._text(p, QRect(panel.x()+90, panel.bottom()-112, panel.width()-180, 42), "Na simulação, o Ladder não é decorativo: ele lê as tags reais do motor industrial. Pressione L durante a execução.", CYAN, 12, True, Qt.AlignHCenter | Qt.TextWordWrap)

    def _draw_opencv_slide(self, p: QPainter) -> None:
        panel = self._draw_slide_base(p, "04 // VISÃO COMPUTACIONAL", "OpenCV mede; o repertório treinado reconhece o padrão do metal_nut", ORANGE)
        steps = [("1 IMAGEM", "MVTec AD"), ("2 CINZA", "intensidade"), ("3 MÁSCARA", "peça/furo"), ("4 ATRIBUTOS", "área, forma, textura"), ("5 REPERTÓRIO", "descritores treinados"), ("6 DECISÃO", "OK/NG")]
        y = panel.y()+235
        start = panel.x()+115
        gap = (panel.width()-230)//(len(steps)-1)
        for i, (a,b) in enumerate(steps):
            x = start + i*gap
            if i < len(steps)-1:
                self._draw_track_h(p, x+50, y, start+(i+1)*gap-50, ORANGE, direction=1)
            r = QRect(x-58, y-58, 116, 116)
            p.fillRect(r, PANEL_DARK); p.setPen(QPen(ORANGE,2)); p.drawRect(r)
            if i == 0:
                self._piece(p, x-15, y-15, True, 30)
            elif i == 1:
                p.fillRect(QRect(x-28, y-28, 56, 56), QColor(96,96,96))
            elif i == 2:
                p.fillRect(QRect(x-30, y-30, 60, 60), GREY); p.fillRect(QRect(x-10,y-10,20,20), PANEL_DARK)
            elif i == 3:
                p.drawEllipse(QRect(x-30,y-28,60,56)); p.drawLine(x-34,y,x+34,y)
            elif i == 4:
                for k in range(4):
                    p.fillRect(QRect(x-30+k*16, y-18+k*5, 10, 36), QColor(80+k*35, 145, 220))
            else:
                self._text(p,QRect(x-32,y-12,64,24),"OK/NG",GREEN,12,True,Qt.AlignHCenter)
            self._text(p, QRect(x-55, y+42, 110, 18), a, WHITE, 9, True, Qt.AlignHCenter)
            self._text(p, QRect(x-55, y+60, 110, 18), b, MUTED, 8, False, Qt.AlignHCenter)
        self._text(p, QRect(panel.x()+105, panel.y()+420, panel.width()-210, 70), "O baseline usa contornos e limiares. O modo final adiciona repertório supervisionado para reconhecer a categoria metal_nut com alta estabilidade durante a demonstração.", WHITE, 13, False, Qt.AlignHCenter | Qt.TextWordWrap)

    def _draw_human_slide(self, p: QPainter) -> None:
        panel = self._draw_slide_base(p, "05 // BANCADA HUMANA", "modelo comparativo: competente, sequencial e variável", YELLOW)
        x0 = panel.x()+145
        y = panel.y()+220
        etapas = [("MASSA", GREEN), ("GEOMETRIA", CYAN), ("SUPERFÍCIE", ORANGE), ("DECISÃO", PURPLE)]
        for i, (label, color) in enumerate(etapas):
            x = x0 + i*245
            self._human_sprite(p, x, y-85, color)
            self._text(p, QRect(x-80, y-10, 160, 26), label, WHITE, 12, True, Qt.AlignHCenter)
            if i < 3:
                self._draw_track_h(p, x+55, y, x0+(i+1)*245-55, YELLOW, direction=1)
        notes = [
            ("Mesmo gabarito", "humanos e máquina recebem a mesma sequência"),
            ("Variação realista", "tempo, dúvida, fadiga e recuperação mudam o ritmo"),
            ("Erro classificado", "pressa, dúvida, fadiga, critério conservador ou defeito sutil"),
            ("Objetivo", "comparar modos de inspeção, não desvalorizar operador"),
        ]
        for i, (a,b) in enumerate(notes):
            r = QRect(panel.x()+190, panel.y()+398+i*38, panel.width()-380, 30)
            self._text(p, QRect(r.x(), r.y(), 190, r.height()), a, YELLOW, 11, True, Qt.AlignLeft)
            self._text(p, QRect(r.x()+190, r.y(), r.width()-190, r.height()), b, WHITE, 11, False, Qt.AlignLeft)

    def _draw_menu(self, p: QPainter) -> None:
        panel = _fit_rect(self, 0.20, 0.07, 0.60, 0.82)
        self._panel(p, panel, BLUE, "A3 INDUSTRIAL // QT + OPENCV REAL")
        self._text(p, panel.adjusted(0, 50, 0, 0), "simulação industrial · esteira · ladder · inspeção visual", CYAN, 18, True, Qt.AlignHCenter)
        items = [
            ("PEÇAS", self.options.pecas),
            ("HUMANOS", f"{self.options.humanos}/9"),
            ("ESTEIRAS MÁQUINA", f"{self.options.maquinas}/3"),
            ("DIFICULDADE", self.options.dificuldade.upper()),
            ("COMPETÊNCIA", self.options.competencia.upper()),
            ("INTERVALO", f"{self.options.intervalo:.2f}s"),
            ("TEMPO", f"{self._fmt_speed(self.options.fator_tempo)}x"),
            ("DEFEITO SINTÉTICO", f"{self.options.taxa_defeito:.0%}"),
            ("GERAR CATÁLOGO", "SIM" if self.options.gerar_catalogo else "NÃO"),
        ]
        y = panel.y() + 110
        for i, (label, value) in enumerate(items):
            row = QRect(panel.x() + 90, y, panel.width() - 180, 34)
            color = YELLOW if i == self.menu_idx else WHITE
            self._text(p, row, f"{'>' if i == self.menu_idx else ' '} {label:<20} {value}", color, 15, True, Qt.AlignLeft | Qt.AlignVCenter)
            minus = QRect(row.right() - 108, row.y() + 2, 42, 30)
            plus = QRect(row.right() - 54, row.y() + 2, 42, 30)
            self._button(p, minus, "-", lambda ii=i: self._menu_click(ii, -1), GREY)
            self._button(p, plus, "+", lambda ii=i: self._menu_click(ii, 1), GREY)
            y += 48
        self._button(p, QRect(panel.x() + 110, panel.bottom() - 76, 210, 44), "BRIEFING", lambda: setattr(self, "state", "briefing"), GREEN)
        self._button(p, QRect(panel.right() - 320, panel.bottom() - 76, 210, 44), "SAIR", self.close, RED)
        self._text(p, QRect(panel.x(), panel.bottom() - 25, panel.width(), 20), "SETAS/WASD alteram · ENTER avança · F11 tela cheia · TAB alterna telas didáticas", MUTED, 10, False, Qt.AlignHCenter)

    def _menu_click(self, idx: int, delta: int) -> None:
        self.menu_idx = idx
        self.adjust(delta)

    def _draw_briefing(self, p: QPainter) -> None:
        panel = _fit_rect(self, 0.11, 0.08, 0.78, 0.80)
        self._panel(p, panel, PURPLE, "BRIEFING DA CÉLULA VIRTUAL")
        lines = [
            "A visualização principal mostra o fluxo físico: peça entra, pesa, fotografa, roda OpenCV e decide.",
            "A tela Ladder mostra os sinais lógicos: motor, sensor de peso, disparo de câmera, OpenCV ocupado e rejeição.",
            "A esteira mantém cadência fixa. A simulação industrial se forma por fila, não por velocidade visual absurda.",
            "Tempo 2x ou 4x acelera a simulação inteira para ensaios longos, preservando a ordem lógica dos eventos.",
            "Humanos não são modelados como incapazes: fadiga, dúvida e distração alteram tempo e confiança de forma moderada.",
        ]
        y = panel.y() + 90
        for line in lines:
            self._text(p, QRect(panel.x() + 70, y, panel.width() - 140, 44), line, WHITE, 14, False, Qt.AlignLeft | Qt.AlignVCenter)
            y += 58
        self._button(p, QRect(panel.center().x() - 130, panel.bottom() - 82, 260, 48), "INICIAR SIMULAÇÃO", self.start, GREEN)
        self._text(p, QRect(panel.x(), panel.bottom() - 30, panel.width(), 18), "ENTER/ESPAÇO inicia · R retorna", MUTED, 10, False, Qt.AlignHCenter)

    def _draw_process(self, p: QPainter) -> None:
        self._text(p, QRect(24, 16, 390, 42), "MÁQUINA / OpenCV", BLUE, 22, True, Qt.AlignLeft)
        self._text(p, QRect(self.width() - 430, 16, 390, 42), f"BANCADA HUMANA {self.options.humanos}x", PURPLE, 22, True, Qt.AlignRight)
        self._text(p, QRect(0, 28, self.width(), 20), f"ESPAÇO pausa | TAB telas | L ladder | R menu | F11 | tempo {self._fmt_speed(self.options.fator_tempo)}x | t={self.elapsed:06.1f}s", MUTED, 10, False, Qt.AlignHCenter)
        machine_img = QRect(38, 82, 168, 168)
        human_img = QRect(self.width() - 206, 82, 168, 168)
        self._image_box(p, machine_img, BLUE, "ORIGEM MÁQUINA")
        self._image_box(p, human_img, PURPLE, "ORIGEM HUMANOS")
        self._score_box(p, QRect(250, 92, 310, 170), BLUE, "SCORE MÁQUINA", self.score_m)
        self._score_box(p, QRect(self.width() - 560, 92, 310, 170), PURPLE, "SCORE HUMANOS", self.score_h)
        panel_y = max(300, int(self.height() * 0.33))
        panel_h = min(420, max(330, self.height() - panel_y - 170))
        panel_w = int(self.width() * 0.455)
        machine_panel = QRect(38, panel_y, panel_w, panel_h)
        human_panel = QRect(self.width() - 38 - panel_w, panel_y, panel_w, panel_h)
        self._machine_panel(p, machine_panel, machine_img)
        self._human_panel(p, human_panel, human_img)
        self._text(p, QRect(0, self.height() - 42, self.width(), 20), "peças verdes indicam aprovação; vermelhas indicam reprovação. O modo Ladder pisca os sinais reais da célula.", MUTED, 10, False, Qt.AlignHCenter)

    def _image_box(self, p: QPainter, rect: QRect, accent: QColor, label: str) -> None:
        p.fillRect(rect, GREY)
        inner = rect.adjusted(12, 12, -12, -28)
        p.fillRect(inner, QColor(31, 28, 24))
        if self.last_image:
            pix = QPixmap.fromImage(self.last_image).scaled(inner.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawPixmap(inner.center().x() - pix.width() // 2, inner.center().y() - pix.height() // 2, pix)
        self._text(p, QRect(rect.x(), rect.bottom() - 24, rect.width(), 12), label, MUTED, 9, True, Qt.AlignHCenter)
        self._text(p, QRect(rect.x(), rect.bottom() - 11, rect.width(), 12), self.last_name[:24], GREEN, 9, True, Qt.AlignHCenter)

    def _score_box(self, p: QPainter, rect: QRect, accent: QColor, title: str, score: Score) -> None:
        self._panel(p, rect, accent, title)
        lines = [
            ("TOTAL", score.total, WHITE),
            ("SUCESSO", score.sucesso, GREEN),
            ("APR. ERRADO", score.aprovado_errado, RED),
            ("REP. ERRADO", score.reprovado_errado, YELLOW),
            ("PEÇAS/MIN", f"{score.pmin:.1f}", WHITE),
            ("P/H", f"{score.ph:.0f}", WHITE),
            ("% SUCESSO", f"{score.pct:.1%}", CYAN),
        ]
        y = rect.y() + 40
        for name, value, color in lines:
            self._text(p, QRect(rect.x() + 18, y, 120, 18), name, MUTED, 9, True, Qt.AlignLeft)
            self._text(p, QRect(rect.x() + 150, y, 120, 18), str(value), color, 10, True, Qt.AlignLeft)
            y += 18

    def _machine_panel(self, p: QPainter, rect: QRect, origin: QRect) -> None:
        self._panel(p, rect, BLUE, "")
        self._text(
            p,
            QRect(rect.x() + rect.width() // 2 - 220, rect.y() - 30, 430, 24),
            f"ESTEIRA AUTOMATIZADA // {self.options.maquinas} LINHA(S)",
            BLUE,
            11,
            True,
            Qt.AlignHCenter | Qt.AlignVCenter,
        )
        x_trunk = rect.x() + 88
        y_top = origin.bottom()
        lane_ys = [rect.y() + 78 + i * (rect.height() - 124) / max(1, self.options.maquinas - 1) for i in range(self.options.maquinas)]
        # Tronco esquerdo contínuo: entra da imagem, atravessa o painel e alimenta todas as linhas.
        self._draw_track_v(p, x_trunk, y_top, rect.bottom() - 48, BLUE, direction=1)
        for i, y in enumerate(lane_ys):
            self._draw_track_h(p, x_trunk, int(y), rect.right() - 46, BLUE, direction=1)
            for label, frac in [("PESO", 0.28), ("FOTO", 0.56), ("DEC", 0.86)]:
                sx = int(x_trunk + (rect.right() - 60 - x_trunk) * frac)
                p.setPen(QPen(BLUE, 2))
                p.drawLine(sx, int(y) - 48, sx, int(y) + 48)
                self._text(p, QRect(sx - 40, int(y) - 70, 80, 18), label, WHITE, 8, True, Qt.AlignHCenter)
        # Reforço do tronco em primeiro plano nas junções: vertical sobre horizontal.
        self._draw_track_v(p, x_trunk, max(y_top, rect.y() + 36), rect.bottom() - 48, BLUE, direction=1)
        for lane_idx, lane in enumerate(self.machine_lanes):
            y = lane_ys[min(lane_idx, len(lane_ys) - 1)]
            for job in lane.jobs:
                x, yy = self._machine_position(rect, x_trunk, int(y), job)
                approved = job.result.decisao == DecisaoInspecao.APROVADA if job.result else True
                self._piece(p, x, yy, approved)
                self._text(p, QRect(x - 20, yy + 18, 70, 12), job.item.id_peca[-7:], WHITE, 8, True, Qt.AlignLeft)
        for qidx, sample in enumerate(self.machine_queue[:10]):
            self._piece(p, x_trunk - 8, rect.y() + 48 + qidx * 20, True, size=14)

    def _machine_position(self, rect: QRect, x_trunk: int, lane_y: int, job: MachineJob) -> tuple[int, int]:
        end_x = rect.right() - 58
        if job.stage == 0:
            return x_trunk - 8, int(rect.y() + 48 + min(1, job.t / max(job.dur, 0.01)) * (lane_y - rect.y() - 48))
        progress = min(1.0, job.t / max(job.dur, 0.01))
        zones = {1: 0.28, 2: 0.42, 3: 0.56, 4: 0.84}
        frac = zones.get(job.stage, 0.95)
        x = int(x_trunk + (end_x - x_trunk) * (frac + progress * 0.10))
        return x, lane_y - 8

    def _human_panel(self, p: QPainter, rect: QRect, origin: QRect) -> None:
        self._panel(p, rect, PURPLE, "")
        self._text(
            p,
            QRect(rect.x() + rect.width() // 2 - 220, rect.y() - 30, 430, 24),
            f"BANCADA HUMANA // {self.options.humanos} POSTOS",
            PURPLE,
            11,
            True,
            Qt.AlignHCenter | Qt.AlignVCenter,
        )
        x_trunk = rect.right() - 88
        y_top = origin.bottom()
        rows = max(1, math.ceil(self.options.humanos / 3))
        row_ys = [rect.y() + 78 + i * (rect.height() - 124) / max(1, rows - 1) for i in range(rows)]
        # Tronco direito contínuo: vem da origem, entra no painel e alimenta todas as baias.
        self._draw_track_v(p, x_trunk, y_top, rect.bottom() - 48, PURPLE, direction=1)
        for y in row_ys:
            self._draw_track_h(p, x_trunk, int(y), rect.x() + 50, PURPLE, direction=-1)
        # Reforça o tronco em primeiro plano nas junções para não parecer interrompido.
        self._draw_track_v(p, x_trunk, max(y_top, rect.y() + 36), rect.bottom() - 48, PURPLE, direction=1)
        for idx, post in enumerate(self.humans):
            row, col = divmod(idx, 3)
            y = int(row_ys[min(row, len(row_ys)-1)])
            # Disposição visual: H1/H4/H7 ficam à direita, próximos ao alimentador.
            x = int(rect.x() + 110 + (2 - col) * ((rect.width() - 220) / 2))
            self._human_sprite(p, x, y - 66, self._human_color(post))
            self._text(p, QRect(x - 25, y - 88, 50, 16), f"H{idx+1}", WHITE, 8, True, Qt.AlignHCenter)
            status = "livre"
            if post.travelling is not None:
                status = "chegando"
            elif post.result is not None:
                status = post.result.status.value
            self._text(p, QRect(x - 55, y + 20, 110, 18), status, self._human_color(post), 8, True, Qt.AlignHCenter)
            p.setPen(QPen(PURPLE, 2))
            p.drawLine(x, y - 52, x, y + 25)
            if post.travelling is not None:
                prog = min(1.0, post.travel_t / max(post.travel_dur, 0.01))
                tx = int(x_trunk - prog * (x_trunk - x))
                self._piece(p, tx, y - 8, True, 15)
            elif post.item is not None and post.result is not None:
                approved = post.result.decisao == DecisaoInspecao.APROVADA
                self._piece(p, x - 8, y - 8, approved, 15)
        for qidx, sample in enumerate(self.human_queue[:12]):
            self._piece(p, x_trunk - 8, rect.y() + 48 + qidx * 17, True, 13)

    def _draw_signal_map_overlay(self, p: QPainter) -> None:
        rect = _fit_rect(self, 0.11, 0.12, 0.78, 0.74)
        p.fillRect(rect, QColor(4, 5, 8, 232))
        self._panel(p, rect, CYAN, "MAPA DE SINAIS DA CÉLULA")
        rows = [
            ("AUTOMAÇÃO", "S_ENTRADA", self.plc.S_ENTRADA),
            ("AUTOMAÇÃO", "S_PESO_POS", self.plc.S_PESO_POS),
            ("AUTOMAÇÃO", "T_PESAGEM_DN", self.plc.T_PESAGEM_DN),
            ("AUTOMAÇÃO", "MASSA_OK / MASSA_NG", self.plc.MASSA_OK or self.plc.MASSA_NG),
            ("AUTOMAÇÃO", "Q_CAMERA_TRIGGER", self.plc.Q_CAMERA_TRIGGER),
            ("AUTOMAÇÃO", "VISION_BUSY / DONE", self.plc.VISION_BUSY or self.plc.VISION_DONE),
            ("AUTOMAÇÃO", "Q_APROVA / Q_REJEITA", self.plc.Q_APROVA or self.plc.Q_REJEITA),
            ("HUMANO", "H_FILA_HUMANA", self.plc.H_FILA_HUMANA),
            ("HUMANO", "H_POSTO_OCUPADO", self.plc.H_POSTO_OCUPADO),
            ("HUMANO", "H_ANALISANDO", self.plc.H_ANALISANDO),
            ("HUMANO", "H_DECISAO", self.plc.H_DECISAO),
            ("HUMANO", "H_FADIGA_ALTA", self.plc.H_FADIGA_ALTA),
        ]
        y = rect.y() + 70
        for grupo, nome, ligado in rows:
            color = GREEN if ligado else MUTED
            self._text(p, QRect(rect.x() + 80, y, 180, 22), grupo, GREY, 10, True, Qt.AlignLeft)
            self._text(p, QRect(rect.x() + 250, y, 300, 22), nome, WHITE, 11, True, Qt.AlignLeft)
            self._text(p, QRect(rect.right() - 190, y, 120, 22), "ON" if ligado else "OFF", color, 11, True, Qt.AlignRight)
            y += 34
        self._text(p, QRect(rect.x(), rect.bottom() - 38, rect.width(), 20), "TAB avança para Ciclo/Pipeline · L abre Ladder completo", MUTED, 10, False, Qt.AlignHCenter)

    def _draw_pipeline_overlay(self, p: QPainter) -> None:
        rect = _fit_rect(self, 0.13, 0.16, 0.74, 0.64)
        p.fillRect(rect, QColor(4, 5, 8, 228))
        self._panel(p, rect, ORANGE, "CICLO DA MÁQUINA E PIPELINE OPENCV")
        etapas = [
            ("1) Entrada", "S_ENTRADA"),
            ("2) Pesagem", "S_PESO_POS + T_PESAGEM_DN"),
            ("3) Captura", "Q_CAMERA_TRIGGER"),
            ("4) OpenCV", "VISION_BUSY -> VISION_DONE"),
            ("5) Decisão", "MASSA_OK + VISION_OK -> Q_APROVA"),
            ("6) Rejeição", "MASSA_NG ou VISION_NG -> Q_REJEITA"),
            ("7) Finalização", "PECA_FINALIZADA"),
        ]
        y = rect.y() + 74
        for titulo, tags in etapas:
            self._text(p, QRect(rect.x() + 70, y, 240, 22), titulo, WHITE, 12, True, Qt.AlignLeft)
            self._text(p, QRect(rect.x() + 325, y, rect.width() - 380, 22), tags, CYAN, 11, False, Qt.AlignLeft)
            y += 42
        if self.snapshot is not None:
            by_stage = self.snapshot.pieces_by_stage
            resumo = f"Fila maq={by_stage.get('fila_maquina', 0)} | Pesagem={by_stage.get('pesagem', 0)} | Foto/OpenCV={by_stage.get('foto_opencv', 0)} | Fila humana={by_stage.get('fila_humana', 0)}"
            self._text(p, QRect(rect.x() + 40, rect.bottom() - 70, rect.width() - 80, 20), resumo, YELLOW, 10, True, Qt.AlignHCenter)
        self._text(p, QRect(rect.x(), rect.bottom() - 38, rect.width(), 20), "TAB retorna ao processo/mapa · + e - alteram velocidade", MUTED, 10, False, Qt.AlignHCenter)

    def _draw_ladder_overlay(self, p: QPainter) -> None:
        """Desenha dois CLPs virtuais separados: automação e bancada humana."""
        rect = _fit_rect(self, 0.07, 0.10, 0.86, 0.78)
        p.fillRect(rect, QColor(4, 5, 8, 238))
        self._panel(p, rect, GREEN, "LADDER / CLPs VIRTUAIS")

        gap = 28
        half = (rect.width() - 120 - gap) // 2
        auto_rect = QRect(rect.x() + 60, rect.y() + 62, half, rect.height() - 135)
        human_rect = QRect(auto_rect.right() + gap, rect.y() + 62, half, rect.height() - 135)
        self._ladder_section(
            p,
            auto_rect,
            BLUE,
            "CLP AUTOMAÇÃO / OpenCV",
            [
                ("MOTOR ESTEIRA", [("FILA MÁQ", self.plc.machine_queue_waiting), ("LINHA LIVRE", self.plc.machine_lane_free), ("RUN", self.plc.motor_main)], self.plc.motor_main),
                ("TRANSPORTE", [("MOTOR", self.plc.motor_main), ("PEÇA MOV", self.plc.machine_transport), ("FILA", self.plc.machine_queue_waiting)], self.plc.machine_transport),
                ("PESAGEM", [("SENSOR PESO", self.plc.sensor_peso), ("TIMER 0,5s", self.plc.sensor_peso), ("PESO OK", self.plc.peso_ok)], self.plc.peso_ok),
                ("FOTO / OPENCV", [("PEÇA CÂM", self.plc.camera_start), ("TRIGGER", self.plc.camera_start), ("CV BUSY", self.plc.opencv_busy)], self.plc.camera_start or self.plc.opencv_busy),
                ("DECISÃO", [("CV DONE", self.plc.opencv_done), ("OK", self.plc.decision_ok), ("NG", self.plc.reject_gate)], self.plc.decision_ok or self.plc.reject_gate),
                ("ATUADOR", [("RESULTADO NG", self.plc.reject_gate), ("SAÍDA", self.plc.opencv_done)], self.plc.reject_gate),
            ],
        )
        self._ladder_section(
            p,
            human_rect,
            PURPLE,
            "CLP BANCADA HUMANA",
            [
                ("MOTOR ESTEIRA H", [("FILA HUMANA", self.plc.human_queue_waiting), ("POSTO LIVRE", self.plc.human_post_free), ("RUN", self.plc.human_feed or self.plc.human_busy)], self.plc.human_feed or self.plc.human_busy),
                ("ENVIO BAIA", [("PEÇA CHEG", self.plc.human_feed), ("CHEGOU", self.plc.human_arrived), ("POSTO LIVRE", self.plc.human_post_free)], self.plc.human_feed or self.plc.human_arrived),
                ("INSPEÇÃO", [("POSTO BUSY", self.plc.human_busy), ("AGUARDA BOTÃO", self.plc.human_decision)], self.plc.human_busy),
                ("BOTÃO HUMANO", [("APROVA", self.plc.human_approve), ("REPROVA", self.plc.human_reject), ("REGISTRO", self.plc.human_decision)], self.plc.human_decision),
                ("SAÍDA HUMANA", [("DECISÃO OK", self.plc.human_approve), ("DECISÃO NG", self.plc.human_reject)], self.plc.human_approve or self.plc.human_reject),
            ],
        )
        self._text(p, QRect(rect.x(), rect.bottom() - 48, rect.width(), 24), "CLPs separados: automação à esquerda, bancada humana à direita · contatos verdes = verdadeiro · L retorna ao processo", MUTED, 11, False, Qt.AlignHCenter)

    def _ladder_section(self, p: QPainter, rect: QRect, accent: QColor, title: str, rungs: list[tuple[str, list[tuple[str, bool]], bool]]) -> None:
        self._panel(p, rect, accent, title)
        left = rect.x() + 34
        right = rect.right() - 34
        usable_h = max(1, rect.height() - 78)
        spacing = usable_h // max(1, len(rungs))
        y = rect.y() + 58
        for label, contacts, coil in rungs:
            self._rung(p, left, right, y, label, contacts, coil, accent)
            y += spacing

    def _rung(self, p: QPainter, left: int, right: int, y: int, label: str, contacts: list[tuple[str, bool]], coil: bool, accent: QColor) -> None:
        rail = QColor(155, 165, 185)
        p.setPen(QPen(rail, 3))
        p.drawLine(left, y, right, y)
        p.drawLine(left, y - 24, left, y + 24)
        p.drawLine(right, y - 24, right, y + 24)
        self._text(p, QRect(left, y - 40, 155, 18), label, accent if coil else MUTED, 9, True, Qt.AlignLeft)
        span = max(1, right - left - 190)
        step = min(132, max(92, span // max(1, len(contacts))))
        x = left + 125
        for name, on in contacts:
            color = GREEN if on else DARK_QCOLOR()
            p.setPen(QPen(color, 3))
            p.drawLine(x, y - 16, x, y + 16)
            p.drawLine(x + 28, y - 16, x + 28, y + 16)
            self._text(p, QRect(x - 35, y + 20, 105, 15), name, WHITE if on else MUTED, 7, True, Qt.AlignHCenter)
            x += step
        p.setPen(QPen(GREEN if coil else DARK_QCOLOR(), 4))
        p.drawEllipse(QRect(right - 62, y - 18, 36, 36))

    def _draw_final(self, p: QPainter) -> None:
        rect = _fit_rect(self, 0.18, 0.15, 0.64, 0.62)
        self._panel(p, rect, CYAN, "RELATÓRIO FINAL DA SIMULAÇÃO")
        y = rect.y() + 80
        for line in self.final_lines:
            self._text(p, QRect(rect.x() + 80, y, rect.width() - 160, 34), line, WHITE, 15, True, Qt.AlignHCenter)
            y += 48
        self._button(p, QRect(rect.center().x() - 120, rect.bottom() - 78, 240, 44), "VOLTAR AO MENU", lambda: setattr(self, "state", "menu"), GREEN)

    # ------------------------------------------------------------------
    # Primitivas de desenho
    # ------------------------------------------------------------------
    def _text(self, p: QPainter, rect: QRect, text: str, color: QColor, size: int, bold: bool = False, align=Qt.AlignLeft) -> None:
        p.setPen(color)
        p.setFont(self._font(size, bold))
        p.drawText(rect, align, str(text))

    def _panel(self, p: QPainter, rect: QRect, accent: QColor, title: str = "") -> None:
        p.fillRect(rect, PANEL)
        p.setPen(QPen(accent, 3))
        p.drawRect(rect)
        inner = rect.adjusted(8, 8, -8, -8)
        p.setPen(QPen(QColor(70, 80, 98), 1))
        p.drawRect(inner)
        if title:
            # Título sem tarja preta: evita caixas visuais sobre os nomes dos scores/esteiras.
            title_rect = QRect(rect.x() + 18, rect.y() + 4, min(rect.width() - 36, 380), 24)
            self._text(p, title_rect, title, accent, 11, True, Qt.AlignLeft | Qt.AlignVCenter)

    def _button(self, p: QPainter, rect: QRect, label: str, action: Callable[[], None], color: QColor) -> None:
        p.fillRect(rect, color)
        p.setPen(QPen(WHITE, 2))
        p.drawRect(rect)
        self._text(p, rect, label, BLACK, 11, True, Qt.AlignHCenter | Qt.AlignVCenter)
        self.buttons.append(Button(rect, label, action, color))

    def _draw_track_h(self, p: QPainter, x1: int, y: int, x2: int, accent: QColor, direction: int = 1) -> None:
        left, right = min(x1, x2), max(x1, x2)
        p.fillRect(QRect(left, y - 7, right - left, 14), TRACK)
        p.setPen(QPen(TRACK_DARK, 2))
        phase = int((self.elapsed * 36) % 24)
        for x in range(left - 24, right + 24, 24):
            xx = x + phase * direction
            p.drawLine(xx, y - 7, xx - 10, y + 7)
        p.setPen(QPen(accent, 2))
        p.drawLine(left, y, right, y)

    def _draw_track_v(self, p: QPainter, x: int, y1: int, y2: int, accent: QColor, direction: int = 1) -> None:
        top, bottom = min(y1, y2), max(y1, y2)
        p.fillRect(QRect(x - 7, top, 14, bottom - top), TRACK)
        p.setPen(QPen(TRACK_DARK, 2))
        phase = int((self.elapsed * 36) % 24)
        for y in range(top - 24, bottom + 24, 24):
            yy = y + phase * direction
            p.drawLine(x - 7, yy, x + 7, yy - 10)
        p.setPen(QPen(accent, 2))
        p.drawLine(x, top, x, bottom)

    def _piece(self, p: QPainter, x: int, y: int, approved: bool, size: int = 18) -> None:
        color = GREEN if approved else RED
        p.fillRect(QRect(x, y, size, size), color)
        p.fillRect(QRect(x + size // 3, y + size // 3, size // 3, size // 3), PANEL_DARK)

    def _human_sprite(self, p: QPainter, x: int, y: int, color: QColor) -> None:
        # Cabeça vertical e corpo estreito, sem braços, para leitura mais limpa no painel.
        p.fillRect(QRect(x - 7, y, 14, 22), color)
        p.fillRect(QRect(x - 8, y + 25, 16, 34), color)
        p.fillRect(QRect(x - 12, y + 62, 24, 4), color)

    def _human_color(self, post: HumanPost) -> QColor:
        fatigue = 0.0
        status = StatusHumano.FOCADO
        if post.result is not None:
            fatigue = max(0.0, min(1.0, post.result.fadiga))
            status = post.result.status
        if status == StatusHumano.DISTRAIDO:
            return ORANGE
        if status == StatusHumano.CANSADO or fatigue > 0.72:
            return RED
        if status == StatusHumano.EM_DUVIDA or fatigue > 0.38:
            return YELLOW
        return GREEN

    @staticmethod
    def _fmt_speed(value: float) -> str:
        return str(int(value)) if float(value).is_integer() else f"{value:.1f}"


def DARK_QCOLOR() -> QColor:
    return QColor(80, 90, 105)


def _fit_rect(widget: QWidget, x: float, y: float, w: float, h: float) -> QRect:
    return QRect(int(widget.width() * x), int(widget.height() * y), int(widget.width() * w), int(widget.height() * h))


def _qimage(path: Path) -> Optional[QImage]:
    img = QImage(str(path))
    return img if not img.isNull() else None


def iniciar_interface_qt(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> None:
    if QApplication is None:  # pragma: no cover - depende do ambiente sem Qt
        raise RuntimeError(
            "PySide6 não está instalado. Instale com `pip install PySide6` ou rode `pip install -r requirements.txt`."
        ) from _QT_IMPORT_ERROR
    app = QApplication.instance()
    if app is None:
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
        app = QApplication(sys.argv)
    widget = IndustrialQtSim(caminho_dataset, config)
    widget.show()
    app.exec()
