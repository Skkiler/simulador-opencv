"""Interface arcade/pixel-art para demonstração do simulador A3.

Esta tela prioriza apresentação: composição limpa, cores sólidas, poucos textos
simultâneos e animação visual das esteiras. A lógica de inspeção existente é
preservada; esta revisão foca a experiência visual, a tela de briefing e o fluxo
mouse/teclado.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import pygame

from src.application.factory import montar_simulacao
from src.domain.entities import AmostraPeca, ResultadoInspecaoAutomatizada, ResultadoInspecaoHumana
from src.domain.enums import ClasseReal, DecisaoInspecao, StatusHumano
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor

W, H = 1280, 720
FPS = 60

BLACK = (4, 5, 8)
INK = (10, 13, 20)
PANEL = (18, 24, 34)
PANEL_2 = (25, 32, 44)
TRACK = (54, 62, 74)
TRACK_DARK = (33, 39, 48)
WHITE = (238, 242, 252)
MUTED = (139, 151, 171)
GRID = (52, 62, 78)
GREEN = (47, 221, 114)
YELLOW = (248, 211, 82)
ORANGE = (244, 139, 72)
RED = (232, 48, 72)
BLUE = (72, 163, 255)
CYAN = (64, 220, 222)
PURPLE = (176, 118, 255)
GREY = (150, 155, 166)
DARK_GREY = (70, 78, 91)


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
        return 60.0 / media if media else 0.0

    @property
    def ph(self) -> float:
        return self.pmin * 60.0


@dataclass(slots=True)
class Opc:
    pecas: int = 60
    humanos: int = 9
    maquinas: int = 1
    dificuldade: str = "medio"
    competencia: str = "alta"
    velocidade: float = 1.0
    intervalo: float = 1.0
    gerar_catalogo: bool = False
    taxa_defeito: float = 0.28


@dataclass(slots=True)
class MachineJob:
    item: AmostraPeca
    img: pygame.Surface | None = None
    res: ResultadoInspecaoAutomatizada | None = None
    stage: int = 0
    t: float = 0.0
    dur: float = 0.55


@dataclass(slots=True)
class MachineLane:
    idx: int
    jobs: list[MachineJob] = field(default_factory=list)
    feed_timer: float = 0.0
    interval: float = 1.0


@dataclass(slots=True)
class HumanPost:
    idx: int
    operador: object
    item: AmostraPeca | None = None
    img: pygame.Surface | None = None
    res: ResultadoInspecaoHumana | None = None
    t: float = 0.0
    dur: float = 0.0

    @property
    def livre(self) -> bool:
        return self.item is None


@dataclass(slots=True)
class ArcadeButton:
    rect: pygame.Rect
    label: str
    action: Callable[[], None]
    color: tuple[int, int, int]


class PixelSim:
    def __init__(self, dataset: Path, config: ConfiguracaoSimulacao):
        pygame.init()
        pygame.display.set_caption("A3 Arcade // OpenCV Real")
        self.fullscreen = False
        self.display = pygame.display.set_mode((W, H), pygame.RESIZABLE)
        # Superfície lógica 16:9. Em fullscreen ela é escalada preservando proporção,
        # sem o achatamento vertical que deixava os textos borrados em 16:9.
        self.screen = pygame.Surface((W, H)).convert()
        self._render_rect = pygame.Rect(0, 0, W, H)
        self.clock = pygame.time.Clock()
        self.font_title = pygame.font.SysFont("consolas", 28, bold=True)
        self.font_h1 = pygame.font.SysFont("consolas", 21, bold=True)
        self.font_h2 = pygame.font.SysFont("consolas", 16, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 13, bold=True)
        self.font_tiny = pygame.font.SysFont("consolas", 11, bold=True)
        self.dataset = Path(dataset)
        self.config = config
        self.opc = Opc(config.limite_amostras, max(1, min(9, config.quantidade_humanos)), max(1, min(3, config.quantidade_esteiras_maquina)))
        self.state = "menu"
        self.menu_i = 0
        self.running = True
        self.paused = False
        self.elapsed = 0.0
        self.buttons: list[ArcadeButton] = []
        self.engine = None
        self.repo = None
        self.samples: list[AmostraPeca] = []
        self.machine_lanes: list[MachineLane] = []
        self.humans: list[HumanPost] = []
        self.machine_waiting: list[AmostraPeca] = []
        self.human_waiting: list[AmostraPeca] = []
        self.idx_m = 0
        self.idx_h = 0
        self._machine_feed = 0.0
        self._human_feed = 0.0
        self.score_m = Score()
        self.score_h = Score()
        self.last_img: pygame.Surface | None = None
        self.last_name = "---"
        self.final_msg: list[str] = []

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self._events()
            if self.state == "sim" and not self.paused:
                self.update(dt * self.opc.velocidade)
            self.draw()
            self._present()
        pygame.quit()

    def _events(self) -> None:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                self._key(e.key)
            elif e.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.display = pygame.display.set_mode(e.size, pygame.RESIZABLE)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self._click(self._to_canvas(e.pos))

    def _key(self, key: int) -> None:
        if key == pygame.K_F11:
            self.toggle_fullscreen()
            return
        if key == pygame.K_ESCAPE:
            if self.state == "sim":
                self.state = "menu"
            else:
                self.running = False
            return
        if self.state == "menu":
            if key in (pygame.K_UP, pygame.K_w):
                self.menu_i = (self.menu_i - 1) % 8
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.menu_i = (self.menu_i + 1) % 8
            elif key in (pygame.K_LEFT, pygame.K_a):
                self.adjust(-1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.adjust(1)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.state = "briefing"
        elif self.state == "briefing":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start()
            elif key == pygame.K_r:
                self.state = "menu"
        elif self.state == "sim":
            if key == pygame.K_SPACE:
                self.paused = not self.paused
            elif key == pygame.K_r:
                self.state = "menu"
        elif self.state == "final" and key in (pygame.K_RETURN, pygame.K_r):
            self.state = "menu"

    def _click(self, pos: tuple[int, int]) -> None:
        for btn in self.buttons:
            if btn.rect.collidepoint(pos):
                btn.action()
                break

    def toggle_fullscreen(self) -> None:
        """Alterna fullscreen preenchendo o display real, mas mantendo layout lógico."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.display = pygame.display.set_mode((W, H), pygame.RESIZABLE)

    def _to_canvas(self, pos: tuple[int, int]) -> tuple[int, int]:
        rect = self._render_rect
        if rect.w <= 0 or rect.h <= 0:
            return pos
        x = int((pos[0] - rect.x) * W / rect.w)
        y = int((pos[1] - rect.y) * H / rect.h)
        return (clamp(x, 0, W - 1), clamp(y, 0, H - 1))

    def _mouse_canvas(self) -> tuple[int, int]:
        return self._to_canvas(pygame.mouse.get_pos())

    def _present(self) -> None:
        dw, dh = self.display.get_size()
        if dw <= 0 or dh <= 0:
            return
        scale = min(dw / W, dh / H)
        target_w = max(1, int(W * scale))
        target_h = max(1, int(H * scale))
        x = (dw - target_w) // 2
        y = (dh - target_h) // 2
        self._render_rect = pygame.Rect(x, y, target_w, target_h)
        self.display.fill(BLACK)
        if target_w == W and target_h == H:
            self.display.blit(self.screen, (x, y))
        else:
            # Escala uniforme em 16:9; evita distorção e melhora a legibilidade.
            scaled = pygame.transform.smoothscale(self.screen, (target_w, target_h))
            self.display.blit(scaled, (x, y))
        pygame.display.flip()

    def adjust(self, d: int) -> None:
        if self.menu_i == 0:
            self.opc.pecas = max(10, min(240, self.opc.pecas + d * 10))
        elif self.menu_i == 1:
            self.opc.humanos = max(1, min(9, self.opc.humanos + d))
        elif self.menu_i == 2:
            self.opc.maquinas = max(1, min(3, self.opc.maquinas + d))
        elif self.menu_i == 3:
            vals = ["facil", "medio", "dificil"]
            self.opc.dificuldade = vals[(vals.index(self.opc.dificuldade) + d) % 3]
        elif self.menu_i == 4:
            vals = ["media", "alta", "elite"]
            self.opc.competencia = vals[(vals.index(self.opc.competencia) + d) % 3]
        elif self.menu_i == 5:
            self.opc.intervalo = max(0.35, min(2.5, round(self.opc.intervalo + d * 0.1, 2)))
        elif self.menu_i == 6:
            self.opc.taxa_defeito = max(0.0, min(0.8, round(self.opc.taxa_defeito + d * 0.05, 2)))
        elif self.menu_i == 7:
            self.opc.gerar_catalogo = not self.opc.gerar_catalogo

    def start(self) -> None:
        ds = self.dataset
        if self.opc.gerar_catalogo:
            dest = Path("data/processed/catalogo_game")
            try:
                MVTecDatasetPreprocessor(self.config.semente).criar_catalogo_simulacao(ds, dest, self.opc.pecas, 1, self.opc.taxa_defeito)
                ds = dest
            except Exception:
                pass
        cfg = ConfiguracaoSimulacao(
            semente=self.config.semente,
            limite_amostras=self.opc.pecas,
            dificuldade=self.opc.dificuldade,
            competencia_humana=self.opc.competencia,
            quantidade_humanos=self.opc.humanos,
            quantidade_esteiras_maquina=self.opc.maquinas,
            massa=self.config.massa,
            tempos_maquina=self.config.tempos_maquina,
        )
        self.engine, self.repo, _ = montar_simulacao(ds, cfg)
        self.samples = self.repo.listar_amostras(self.opc.pecas)
        self.machine_lanes = [MachineLane(i, interval=self.opc.intervalo) for i in range(self.opc.maquinas)]
        self.humans = [HumanPost(i, op) for i, op in enumerate(self.engine.operadores[: self.opc.humanos])]
        self.idx_m = 0
        self.idx_h = 0
        self.machine_waiting = []
        self.human_waiting = []
        self._machine_feed = 0.0
        self._human_feed = 0.0
        self.score_m = Score()
        self.score_h = Score()
        self.elapsed = 0.0
        self.last_img = None
        self.last_name = "---"
        self.paused = False
        self.state = "sim"

    def update(self, dt: float) -> None:
        self.elapsed += dt
        self.update_machine(dt)
        self.update_humans(dt)
        if self.done():
            self.finish()

    def done(self) -> bool:
        return (
            bool(self.samples)
            and self.idx_m >= len(self.samples)
            and not self.machine_waiting
            and all(not l.jobs for l in self.machine_lanes)
            and self.idx_h >= len(self.samples)
            and not self.human_waiting
            and all(h.livre for h in self.humans)
        )

    def finish(self) -> None:
        self.final_msg = [
            f"MÁQUINA  total {self.score_m.total} | sucesso {self.score_m.sucesso} | {self.score_m.pct:.1%}",
            f"MÁQUINA  aprovado errado {self.score_m.aprovado_errado} | reprovado errado {self.score_m.reprovado_errado}",
            f"MÁQUINA  {self.score_m.pmin:.1f} peças/min | {self.score_m.ph:.0f} peças/h",
            f"HUMANOS  total {self.score_h.total} | sucesso {self.score_h.sucesso} | {self.score_h.pct:.1%}",
            f"HUMANOS  aprovado errado {self.score_h.aprovado_errado} | reprovado errado {self.score_h.reprovado_errado}",
            f"HUMANOS  {self.score_h.pmin:.1f} peças/min | {self.score_h.ph:.0f} peças/h",
        ]
        self.state = "final"

    def update_machine(self, dt: float) -> None:
        # Cadência fixa: a esteira não acelera/desacelera artificialmente. Se a
        # linha atrasar, as peças acumulam no alimentador visual.
        machine_interval = self.opc.intervalo
        self._machine_feed += dt
        if self.idx_m < len(self.samples) and self._machine_feed >= machine_interval and len(self.machine_waiting) < 40:
            sample = self.samples[self.idx_m]
            self.idx_m += 1
            self._machine_feed = 0.0
            self.machine_waiting.append(sample)
            self.show(sample)

        for lane in self.machine_lanes:
            if self.machine_waiting and self._machine_lane_accepts_new_piece(lane):
                sample = self.machine_waiting.pop(0)
                lane.jobs.append(MachineJob(item=sample, img=load_img(sample.caminho_imagem, (64, 64)), stage=0, t=0.0, dur=0.55))

            for job in list(lane.jobs):
                job.t += dt
                if job.t < job.dur:
                    continue
                if job.stage == 0:
                    # Chegou à balança: pausa real de pesagem.
                    job.stage = 1
                    job.t = 0.0
                    job.dur = 0.50
                elif job.stage == 1:
                    # Pesagem livre: acelera para câmera, mas com velocidade fixa de esteira.
                    job.stage = 2
                    job.t = 0.0
                    job.dur = 0.45
                elif job.stage == 2:
                    # Chegou à câmera/foto. Nesta fase a balança já pode receber outra peça.
                    job.stage = 3
                    job.t = 0.0
                    job.dur = 0.30
                elif job.stage == 3:
                    # OpenCV real roda somente aqui.
                    job.res = self.engine.celula.processar(job.item)
                    job.stage = 4
                    job.t = 0.0
                    job.dur = 0.55
                else:
                    self.score_m.add(job.item.classe_esperada, job.res.decisao, job.res.tempo_total_s)
                    lane.jobs.remove(job)

    def _machine_lane_accepts_new_piece(self, lane: MachineLane) -> bool:
        # Uma mesma esteira pode receber peça na pesagem quando a anterior já
        # avançou para foto/decisão. Isso cria fluxo contínuo sem simular
        # velocidade variável absurda.
        return all(job.stage >= 2 for job in lane.jobs) and len(lane.jobs) < 3

    def update_humans(self, dt: float) -> None:
        # Cadência fixa e justa: humanos recebem a mesma esteira contínua. A fila
        # aumenta quando todos estão ocupados, em vez de acelerar ou pausar a chegada.
        human_interval = self.opc.intervalo

        self._human_feed += dt
        if self.idx_h < len(self.samples) and self._human_feed >= human_interval and len(self.human_waiting) < 60:
            sample = self.samples[self.idx_h]
            self.idx_h += 1
            self._human_feed = 0.0
            self.human_waiting.append(sample)
            self.show(sample)

        for post in self.humans:
            if post.livre and self.human_waiting:
                sample = self.human_waiting.pop(0)
                res = post.operador.inspecionar(sample)
                post.item = sample
                post.img = load_img(sample.caminho_imagem, (34, 34))
                post.res = res
                post.t = 0.0
                post.dur = max(0.1, res.tempo_total_s)

        for post in self.humans:
            if post.livre:
                if hasattr(post.operador, "recuperar"):
                    post.operador.recuperar(dt)
                continue
            post.t += dt
            if post.t >= post.dur:
                self.score_h.add(post.item.classe_esperada, post.res.decisao, post.res.tempo_total_s)
                post.item = None
                post.img = None
                post.res = None
                post.t = 0.0
                post.dur = 0.0

    def show(self, sample: AmostraPeca) -> None:
        self.last_img = load_img(sample.caminho_imagem, (118, 118))
        self.last_name = sample.id_peca

    def draw(self) -> None:
        self.screen.fill(BLACK)
        draw_star_grid(self.screen, self.elapsed)
        self.buttons = []
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "briefing":
            self.draw_briefing()
        elif self.state == "final":
            self.draw_final()
        else:
            self.draw_sim()

    def draw_menu(self) -> None:
        draw_panel(self.screen, 205, 40, 870, 640, BLUE, title="A3 ARCADE // CÉLULA VIRTUAL")
        center_text(self.screen, self.font_small, "SETAS/WASD AJUSTAM  •  ENTER AVANÇA  •  MOUSE CLICA  •  F11 FULLSCREEN", 640, 95, MUTED)
        center_text(self.screen, self.font_h1, "OPEN CV  vs  BANCADA HUMANA", 640, 130, CYAN)
        items = [
            ("PEÇAS", self.opc.pecas),
            ("HUMANOS", f"{self.opc.humanos} / 9"),
            ("ESTEIRAS MÁQUINA", f"{self.opc.maquinas} / 3"),
            ("DIFICULDADE", self.opc.dificuldade.upper()),
            ("COMPETÊNCIA", self.opc.competencia.upper()),
            ("INTERVALO ENVIO", f"{self.opc.intervalo:.2f}s"),
            ("DEFEITO SINTÉTICO", f"{self.opc.taxa_defeito:.0%}"),
            ("GERAR CATÁLOGO", "SIM" if self.opc.gerar_catalogo else "NÃO"),
        ]
        for i, (label, value) in enumerate(items):
            y = 190 + i * 46
            selected = i == self.menu_i
            pygame.draw.rect(self.screen, PANEL_2 if selected else INK, (300, y - 11, 680, 34))
            pygame.draw.rect(self.screen, YELLOW if selected else GRID, (300, y - 11, 680, 34), 2)
            txt(self.screen, self.font_h2, label, 325, y - 4, YELLOW if selected else WHITE)
            txt(self.screen, self.font_h2, str(value), 710, y - 4, GREEN if selected else CYAN)
            self.button(900, y - 9, 28, 30, "-", lambda i=i: (setattr(self, "menu_i", i), self.adjust(-1)), DARK_GREY)
            self.button(940, y - 9, 28, 30, "+", lambda i=i: (setattr(self, "menu_i", i), self.adjust(1)), DARK_GREY)
        self.button(360, 610, 250, 52, "CONTINUAR", lambda: setattr(self, "state", "briefing"), GREEN)
        self.button(670, 610, 250, 52, "SAIR", lambda: setattr(self, "running", False), RED)
        center_text(self.screen, self.font_tiny, "DICA: use preparar-catalogo para uma fila com manifest.csv e imagens já rotuladas.", 640, 690, MUTED)

    def draw_briefing(self) -> None:
        draw_panel(self.screen, 105, 42, 1070, 635, PURPLE, title="BRIEFING VISUAL // COMO LER A SIMULAÇÃO")
        center_text(self.screen, self.font_h1, "A MESMA FILA DE PEÇAS VAI PARA OS DOIS LADOS", 640, 102, CYAN)
        txt(self.screen, self.font_h2, "MÁQUINA", 170, 155, BLUE)
        draw_ladder(self.screen, 170, 192)
        txt(self.screen, self.font_small, "1. PESAGEM: pausa curta", 170, 300, WHITE)
        txt(self.screen, self.font_small, "2. FOTO: OpenCV real roda aqui", 170, 324, WHITE)
        txt(self.screen, self.font_small, "3. DECISÃO: aprova/reprova na saída", 170, 348, WHITE)
        draw_conveyor_path(self.screen, [(170, 430), (170, 485), (480, 485)], self.elapsed, BLUE)
        piece(self.screen, 308, 470, True, 22)
        txt(self.screen, self.font_tiny, "verde = aprovada", 170, 525, GREEN)
        txt(self.screen, self.font_tiny, "vermelho = reprovada", 300, 525, RED)
        txt(self.screen, self.font_h2, "HUMANOS", 700, 155, PURPLE)
        for i, col in enumerate([GREEN, YELLOW, ORANGE, RED]):
            humano(self.screen, 700 + i * 88, 200, col, 0.85)
        txt(self.screen, self.font_small, "A cor indica fadiga acumulada:", 700, 305, WHITE)
        txt(self.screen, self.font_small, "verde → amarelo → vermelho", 700, 329, WHITE)
        txt(self.screen, self.font_small, "postos livres puxam novas peças; se >70% livres, acelera", 700, 365, MUTED)
        draw_human_network(self.screen, 700, 430, 360, 120, 6, self.elapsed)
        center_text(self.screen, self.font_small, "A apresentação prioriza fluxo visual, placares e animação. Logs ficam fora da tela.", 640, 620, MUTED)
        self.button(365, 635, 250, 52, "VOLTAR", lambda: setattr(self, "state", "menu"), DARK_GREY)
        self.button(665, 635, 250, 52, "INICIAR", self.start, GREEN)

    def draw_sim(self) -> None:
        """Tela de processamento: layout simétrico com fluxo visual contínuo.

        Esta rotina mantém a lógica da simulação intacta e reorganiza apenas a
        apresentação: previews nos cantos superiores, placares no topo central e
        dois quadros de esteira com o mesmo tamanho. As peças saem visualmente do
        quadro de imagem, descem por uma esteira vertical e entram nas baias.
        """
        # Cabeçalho discreto, sem competir com os dados centrais.
        txt(self.screen, self.font_title, "MÁQUINA / OpenCV", 28, 22, BLUE)
        txt(self.screen, self.font_title, f"BANCADA HUMANA {len(self.humans)}x", 876, 22, PURPLE)
        center_text(
            self.screen,
            self.font_tiny,
            f"SPACE pausa  |  R menu  |  ESC sai  |  F11 tela cheia  |  t={self.elapsed:05.1f}s  FPS={self.clock.get_fps():04.1f}",
            640,
            30,
            MUTED,
        )

        # Origem das peças nos cantos superiores. As esteiras de conexão são
        # desenhadas antes dos quadros para manter a hierarquia visual correta:
        # esteira no fundo, imagem/placar na frente.
        machine_origin = pygame.Rect(36, 76, 166, 166)
        human_origin = pygame.Rect(1078, 76, 166, 166)

        # Quadros iguais, para máquina e humanos, independentemente da quantidade.
        machine_rect = pygame.Rect(34, 316, 560, 336)
        human_rect = pygame.Rect(686, 316, 560, 336)

        # Conexões vindas do quadro superior. Elas entram no coletor vertical de cada painel.
        self.origin_feed(machine_origin, machine_rect, BLUE)
        self.origin_feed(human_origin, human_rect, PURPLE)

        self.preview(machine_origin.x, machine_origin.y, "ORIGEM MÁQUINA")
        self.preview(human_origin.x, human_origin.y, "ORIGEM HUMANOS")

        # Placar: topo central-esquerdo e topo central-direito.
        self.score_card(246, 86, 280, self.score_m, "SCORE MÁQUINA", BLUE)
        self.score_card(754, 86, 280, self.score_h, "SCORE HUMANOS", PURPLE)

        self.machine_panel(machine_rect.x, machine_rect.y, machine_rect.w, machine_rect.h)
        self.human_panel(human_rect.x, human_rect.y, human_rect.w, human_rect.h)

        center_text(
            self.screen,
            self.font_tiny,
            "peças verdes indicam aprovação; vermelhas indicam reprovação. A posição mostra em qual baia a peça está sendo processada.",
            640,
            704,
            MUTED,
        )
        if self.paused:
            pygame.draw.rect(self.screen, BLACK, (500, 360, 280, 76))
            pygame.draw.rect(self.screen, YELLOW, (500, 360, 280, 76), 3)
            center_text(self.screen, self.font_title, "PAUSADO", 640, 383, YELLOW)

    def origin_feed(self, origin: pygame.Rect, panel: pygame.Rect, color: tuple[int, int, int]) -> None:
        """Desenha a esteira contínua do quadro de imagem ao coletor do painel.

        A máquina alimenta o coletor pela esquerda. O lado humano é espelhado:
        a origem fica no topo direito e entra no coletor vertical da direita.
        """
        start = (origin.centerx, origin.bottom - 6)
        trunk_x = panel.x + panel.w - 85 if color == PURPLE else panel.x + 85
        mid_y = panel.y + 42
        draw_conveyor_path(self.screen, [start, (start[0], mid_y), (trunk_x, mid_y)], self.elapsed, color)

    def preview(self, x: int, y: int, label: str) -> None:
        pygame.draw.rect(self.screen, GREY, (x, y, 166, 166))
        pygame.draw.rect(self.screen, PANEL, (x + 9, y + 9, 148, 148))
        if self.last_img:
            img = pygame.transform.scale(self.last_img, (116, 116))
            self.screen.blit(img, (x + 25, y + 24))
        else:
            center_text(self.screen, self.font_tiny, "SEM PEÇA", x + 83, y + 76, MUTED)
        center_text(self.screen, self.font_tiny, label, x + 83, y + 174, MUTED)
        center_text(self.screen, self.font_tiny, self.last_name[:24], x + 83, y + 192, GREEN)

    def score_card(self, x: int, y: int, w: int, s: Score, title: str, color: tuple[int, int, int]) -> None:
        draw_panel(self.screen, x, y, w, 174, color, title=title)
        rows = [
            ("TOTAL", s.total, WHITE),
            ("SUCESSO", s.sucesso, GREEN),
            ("APR. ERRADO", s.aprovado_errado, RED),
            ("REP. ERRADO", s.reprovado_errado, YELLOW),
            ("PÇAS/MIN", f"{s.pmin:.1f}", WHITE),
            ("P/H", f"{s.ph:.0f}", WHITE),
            ("% SUCESSO", f"{s.pct:.1%}", CYAN),
        ]
        for i, (name, val, c) in enumerate(rows):
            yy = y + 34 + i * 18
            txt(self.screen, self.font_tiny, name, x + 16, yy, MUTED)
            txt(self.screen, self.font_tiny, str(val), x + w - 92, yy, c)

    def machine_panel(self, x: int, y: int, w: int, h: int) -> None:
        draw_panel(self.screen, x, y, w, h, BLUE, title=f"ESTEIRA AUTOMATIZADA // {len(self.machine_lanes)} LINHA(S)")
        lanes = max(1, len(self.machine_lanes))
        trunk_x = x + 85
        top_y = y + 42
        bottom_y = y + h - 48
        lane_cache: list[tuple[MachineLane, int, list[tuple[int, str]], tuple[int, int]]] = []

        # 1) Fundo: baias horizontais e marcadores de estação.
        for lane_idx, lane in enumerate(self.machine_lanes):
            lane_y = y + 82 + lane_idx * ((h - 132) // max(1, lanes - 1)) if lanes > 1 else y + h // 2
            lane_start = (trunk_x, lane_y)
            lane_end = (x + w - 42, lane_y)
            draw_conveyor_path(self.screen, [lane_start, lane_end], self.elapsed + lane_idx * 0.8, BLUE)
            stations = [(x + 190, "PESO"), (x + 340, "FOTO"), (x + 490, "DEC")]
            for sx, label in stations:
                pygame.draw.line(self.screen, BLUE, (sx, lane_y - 42), (sx, lane_y + 46), 2)
                center_text(self.screen, self.font_tiny, label, sx, lane_y - 60, WHITE)
            lane_cache.append((lane, lane_y, stations, lane_end))

        # 2) Meio: coletor vertical por cima das junções horizontais.
        draw_conveyor_path(self.screen, [(trunk_x, top_y), (trunk_x, bottom_y)], self.elapsed, BLUE)
        self.draw_queue_on_path(self.machine_waiting[:5], [(trunk_x, top_y + 8), (trunk_x, bottom_y - 8)], BLUE, vertical=True)

        # 3) Frente: peças e rótulos, sempre por cima das esteiras.
        for lane, lane_y, stations, lane_end in lane_cache:
            for job in lane.jobs:
                progress = clamp(job.t / max(job.dur, 0.01), 0, 1)
                origin = pygame.Rect(36, 76, 166, 166)
                source = (origin.centerx, origin.bottom - 6)
                entry = (trunk_x, y + 42)
                lane_entry = (trunk_x, lane_y)
                if job.stage == 0:
                    pts = [source, (source[0], entry[1]), entry, lane_entry, (stations[0][0] - 12, lane_y)]
                    px, py = path_point(pts, progress)
                elif job.stage == 1:
                    px, py = stations[0][0] - 12, lane_y
                elif job.stage == 2:
                    px, py = path_point([(stations[0][0] - 10, lane_y), (stations[1][0] - 12, lane_y)], progress)
                elif job.stage == 3:
                    px, py = stations[1][0] - 12, lane_y
                else:
                    px, py = path_point([(stations[1][0] - 10, lane_y), (stations[2][0] - 12, lane_y), (lane_end[0] - 24, lane_y)], progress)
                ok = True if job.res is None else job.res.decisao == DecisaoInspecao.APROVADA
                piece(self.screen, int(px), int(py) - 12, ok, 24)
                center_text(self.screen, self.font_tiny, job.item.id_peca[-6:], int(px) + 12, int(py) + 22, WHITE)

    def human_panel(self, x: int, y: int, w: int, h: int) -> None:
        draw_panel(self.screen, x, y, w, h, PURPLE, title=f"BANCADA HUMANA // {len(self.humans)} POSTOS")
        layout = self.draw_human_network_in_panel(x, y, w, h, len(self.humans))
        trunk_x = layout["trunk_x"]
        top_y = layout["top_y"]
        bottom_y = layout["bottom_y"]
        self.draw_queue_on_path(self.human_waiting[:8], [(trunk_x, top_y + 8), (trunk_x, bottom_y - 8)], PURPLE, vertical=True)

        cols = 3
        rows = max(1, min(3, (len(self.humans) + 2) // 3))
        grid_left = layout["grid_left"]
        grid_right = layout["grid_right"]
        grid_top = layout["grid_top"]
        row_gap = layout["row_gap"]
        col_gap = (grid_right - grid_left) // max(1, cols - 1)

        for i, post in enumerate(self.humans):
            col = i % cols
            row = i // cols
            if row >= rows:
                break
            station_x = grid_left + col * col_gap
            track_y = grid_top + row * row_gap
            human_y = track_y - 54
            travel = 1.0
            if not post.livre:
                travel_s = min(1.75, max(1.15, post.dur * 0.26))
                travel = clamp(post.t / travel_s, 0, 1)
            active = (not post.livre) and travel >= 1.0
            fatigue = operator_fatigue(post) if active else 0.0
            color = fatigue_color(fatigue) if active else DARK_GREY
            humano_reto(self.screen, station_x - 12, human_y, color, 0.72)
            center_text(self.screen, self.font_tiny, f"H{i+1}", station_x, human_y - 15, WHITE)
            if not post.livre:
                progress = clamp(post.t / max(post.dur, 0.01), 0, 1)
                origin = pygame.Rect(1078, 76, 166, 166)
                source = (origin.centerx, origin.bottom - 6)
                entry_top = (trunk_x, y + 42)
                lane_entry = (trunk_x, track_y)
                pts = [source, (source[0], entry_top[1]), entry_top, lane_entry, (station_x + 12, track_y)]
                px, py = path_point(pts, travel)
                ok = post.res.decisao == DecisaoInspecao.APROVADA
                piece(self.screen, int(px), int(py) - 10, ok, 18)
                if active:
                    pygame.draw.rect(self.screen, color, (station_x - 24, track_y + 18, int(48 * progress), 4))
            status = "livre" if post.livre else (post.res.status.value if active else "chegando")
            status_color = MUTED if post.livre or not active else color
            center_text(self.screen, self.font_tiny, status, station_x, track_y + 29, status_color)

    def draw_human_network_in_panel(self, x: int, y: int, w: int, h: int, count: int) -> dict[str, int]:
        lanes = max(1, min(3, (count + 2) // 3))
        trunk_x = x + w - 85
        top_y = y + 42
        bottom_y = y + h - 48
        grid_left = x + 60
        grid_right = trunk_x - 52
        grid_top = y + 80
        row_gap = (h - 132) // max(1, lanes - 1) if lanes > 1 else 0

        # Primeiro as baias horizontais; depois o coletor vertical à direita.
        # Assim, na junção, a coluna principal fica na frente e a leitura de
        # conexão com a origem superior fica mais limpa.
        for row in range(lanes):
            yy = grid_top + row * row_gap
            draw_conveyor_path(self.screen, [(trunk_x, yy), (grid_left - 18, yy)], self.elapsed + row * 0.65, PURPLE)
            cols_in_row = min(3, max(0, count - row * 3))
            col_gap = (grid_right - grid_left) // 2 if cols_in_row > 1 else 0
            for col in range(cols_in_row):
                sx = grid_left + col * col_gap if cols_in_row > 1 else grid_left + (grid_right - grid_left) // 2
                pygame.draw.line(self.screen, PURPLE, (sx, yy - 22), (sx, yy + 16), 2)
        draw_conveyor_path(self.screen, [(trunk_x, top_y), (trunk_x, bottom_y)], self.elapsed, PURPLE)
        return {"trunk_x": trunk_x, "top_y": top_y, "bottom_y": bottom_y, "grid_left": grid_left, "grid_right": grid_right, "grid_top": grid_top, "row_gap": row_gap}

    def draw_queue_on_path(self, queue: list[AmostraPeca], pts: list[tuple[int, int]], color: tuple[int, int, int], vertical: bool = False) -> None:
        if not queue:
            return
        for i, _sample in enumerate(queue):
            k = min(0.92, 0.12 + i * 0.12)
            px, py = path_point(pts, k)
            pygame.draw.rect(self.screen, color, (int(px) - 6, int(py) - 6, 12, 12))
            pygame.draw.rect(self.screen, BLACK, (int(px) - 3, int(py) - 3, 6, 6))

    def flow_links(self) -> None:
        # Mantido como método vazio para compatibilidade. O fluxo agora é desenhado
        # por origin_feed(), machine_panel() e human_panel(), evitando esteiras soltas.
        return

    def draw_final(self) -> None:
        draw_panel(self.screen, 215, 90, 850, 570, GREEN, title="RELATÓRIO FINAL // CICLO ENCERRADO")
        center_text(self.screen, self.font_h1, "RESULTADO COMPARATIVO", 640, 145, CYAN)
        for i, line in enumerate(self.final_msg):
            color = BLUE if line.startswith("MÁQUINA") else PURPLE
            txt(self.screen, self.font_h2, line, 280, 215 + i * 42, color if i % 3 == 0 else WHITE)
        vencedor = "MÁQUINA" if self.score_m.pct >= self.score_h.pct else "BANCADA HUMANA"
        center_text(self.screen, self.font_h2, f"MAIOR % DE SUCESSO: {vencedor}", 640, 500, YELLOW)
        self.button(395, 570, 210, 50, "MENU", lambda: setattr(self, "state", "menu"), GREEN)
        self.button(675, 570, 210, 50, "SAIR", lambda: setattr(self, "running", False), RED)

    def button(self, x: int, y: int, w: int, h: int, label: str, action: Callable[[], None], color: tuple[int, int, int]) -> None:
        mouse = self._mouse_canvas()
        rect = pygame.Rect(x, y, w, h)
        fill = brighten(color, 28) if rect.collidepoint(mouse) else color
        pygame.draw.rect(self.screen, fill, rect)
        pygame.draw.rect(self.screen, WHITE, rect, 2)
        center_text(self.screen, self.font_small, label, rect.centerx, rect.centery - 7, BLACK)
        self.buttons.append(ArcadeButton(rect, label, action, color))


def iniciar_interface_game(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> None:
    PixelSim(caminho_dataset, config).run()


def load_img(path: Path, size: tuple[int, int]) -> pygame.Surface:
    try:
        return pygame.transform.smoothscale(pygame.image.load(str(path)).convert(), size)
    except Exception:
        surf = pygame.Surface(size)
        surf.fill(DARK_GREY)
        return surf


def txt(surf: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int, color=WHITE) -> None:
    surf.blit(font.render(str(text), True, color), (x, y))


def center_text(surf: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int, color=WHITE) -> None:
    img = font.render(str(text), True, color)
    surf.blit(img, (x - img.get_width() // 2, y))


def draw_panel(surf: pygame.Surface, x: int, y: int, w: int, h: int, color, title: str = "") -> None:
    pygame.draw.rect(surf, PANEL, (x + 5, y + 5, w, h))
    pygame.draw.rect(surf, PANEL_2, (x, y, w, h))
    pygame.draw.rect(surf, color, (x, y, w, h), 3)
    pygame.draw.rect(surf, GRID, (x + 8, y + 8, w - 16, h - 16), 1)
    if title:
        pygame.draw.rect(surf, BLACK, (x + 18, y - 11, max(130, len(title) * 9), 24))
        font = pygame.font.SysFont("consolas", 14, bold=True)
        txt(surf, font, title, x + 24, y - 7, color)


def draw_star_grid(surf: pygame.Surface, t: float) -> None:
    for i in range(0, W, 64):
        y = int((i * 17 + t * 18) % H)
        surf.set_at((i, y), (28, 35, 50))
    for x in range(0, W, 160):
        pygame.draw.line(surf, (8, 12, 18), (x, 0), (x, H), 1)


def draw_conveyor_path(surf: pygame.Surface, pts: list[tuple[int, int]], t: float, color) -> None:
    if len(pts) < 2:
        return
    for a, b in zip(pts, pts[1:]):
        pygame.draw.line(surf, TRACK_DARK, a, b, 22)
        pygame.draw.line(surf, TRACK, a, b, 14)
        pygame.draw.line(surf, color, a, b, 2)
        draw_ticks(surf, a, b, t)


def draw_ticks(surf: pygame.Surface, a: tuple[int, int], b: tuple[int, int], t: float) -> None:
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    length = max(1, int((dx * dx + dy * dy) ** 0.5))
    if length <= 4:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    # O tick deve avançar no mesmo sentido da polilinha (a -> b).
    # Usar offset positivo evita o efeito visual de esteira andando ao contrário.
    offset = int((t * 55) % 32)
    for d in range(offset, length, 32):
        cx = ax + ux * d
        cy = ay + uy * d
        pygame.draw.line(surf, DARK_GREY, (cx - nx * 5, cy - ny * 5), (cx + nx * 5, cy + ny * 5), 2)


def draw_human_network(surf: pygame.Surface, x: int, y: int, w: int, h: int, count: int, t: float) -> None:
    lanes = min(3, max(1, (count + 2) // 3))
    entry_x = x + 28
    pygame.draw.line(surf, TRACK_DARK, (entry_x, y - 20), (entry_x, y + h - 8), 22)
    pygame.draw.line(surf, TRACK, (entry_x, y - 20), (entry_x, y + h - 8), 14)
    for row in range(lanes):
        yy = y + 38 + row * max(82, (h - 50) // max(1, lanes))
        draw_conveyor_path(surf, [(entry_x, yy), (x + w - 18, yy)], t + row * 0.6, PURPLE)
        pygame.draw.line(surf, TRACK, (entry_x, yy), (entry_x, yy + 8), 14)


def draw_ladder(surf: pygame.Surface, x: int, y: int) -> None:
    pygame.draw.rect(surf, PANEL, (x, y, 360, 84))
    pygame.draw.rect(surf, BLUE, (x, y, 360, 84), 2)
    labels = ["PESO", "FOTO", "DECISÃO"]
    font = pygame.font.SysFont("consolas", 11, bold=True)
    for i, label in enumerate(labels):
        sx = x + 40 + i * 110
        pygame.draw.line(surf, BLUE, (sx, y + 18), (sx, y + 66), 2)
        pygame.draw.rect(surf, GREEN if i < 2 else YELLOW, (sx - 10, y + 38, 20, 16))
        txt(surf, font, label, sx - 22, y + 10, WHITE)


def piece(surf: pygame.Surface, x: int, y: int, ok: bool, size: int = 22) -> None:
    color = GREEN if ok else RED
    pygame.draw.rect(surf, color, (x, y, size, size))
    pygame.draw.rect(surf, brighten(color, 18), (x + 3, y + 3, max(2, size - 6), max(2, size - 6)))
    pygame.draw.rect(surf, BLACK, (x + size // 3, y + size // 3, max(3, size // 3), max(3, size // 3)))


def humano(surf: pygame.Surface, x: int, y: int, color, scale: float = 1.0) -> None:
    s = max(1, int(18 * scale))
    pygame.draw.rect(surf, color, (x + s // 2, y, s, s))
    pygame.draw.rect(surf, color, (x, y + s, s * 2, int(s * 1.75)))
    pygame.draw.rect(surf, color, (x - 3, y + int(s * 2.75), s * 2 + 6, 4))
    pygame.draw.line(surf, color, (x, y + int(s * 1.4)), (x - int(s * 0.8), y + int(s * 2.4)), 3)
    pygame.draw.line(surf, color, (x + s * 2, y + int(s * 1.4)), (x + int(s * 2.8), y + int(s * 2.4)), 3)


def humano_reto(surf: pygame.Surface, x: int, y: int, color, scale: float = 1.0) -> None:
    """Operador compacto: cabeça retangular e corpo estreito, sem braços."""
    s = max(1, int(18 * scale))
    head = pygame.Rect(x + int(s * 0.58), y, int(s * 0.78), int(s * 1.06))
    body = pygame.Rect(x + int(s * 0.46), y + int(s * 1.18), int(s * 1.02), int(s * 1.62))
    base = pygame.Rect(x + int(s * 0.36), y + int(s * 2.88), int(s * 1.22), max(3, int(s * 0.16)))
    pygame.draw.rect(surf, color, head)
    pygame.draw.rect(surf, color, body)
    pygame.draw.rect(surf, color, base)
    pygame.draw.rect(surf, brighten(color, 18), (body.x + 2, body.y + 3, max(2, body.w - 4), 4))



def path_point(pts: list[tuple[int, int]], k: float) -> tuple[float, float]:
    """Retorna um ponto ao longo de uma polilinha com velocidade visual constante."""
    if not pts:
        return 0.0, 0.0
    if len(pts) == 1:
        return float(pts[0][0]), float(pts[0][1])
    k = clamp(k, 0.0, 1.0)
    lengths: list[float] = []
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        seg = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        lengths.append(seg)
        total += seg
    if total <= 0:
        return float(pts[-1][0]), float(pts[-1][1])
    target = total * k
    walked = 0.0
    for idx, seg in enumerate(lengths):
        if walked + seg >= target:
            local = (target - walked) / max(seg, 1e-6)
            a, b = pts[idx], pts[idx + 1]
            return lerp(a[0], b[0], local), lerp(a[1], b[1], local)
        walked += seg
    return float(pts[-1][0]), float(pts[-1][1])

def fatigue_color(f: float) -> tuple[int, int, int]:
    f = clamp(f, 0.0, 1.0)
    if f < 0.55:
        return lerp_color(GREEN, YELLOW, f / 0.55)
    return lerp_color(YELLOW, RED, (f - 0.55) / 0.45)


def operator_fatigue(post: HumanPost) -> float:
    if post.res is not None:
        return float(post.res.fadiga)
    estado = getattr(post.operador, "estado", None)
    return float(getattr(estado, "fadiga", 0.0))


def lerp_color(a, b, k: float) -> tuple[int, int, int]:
    k = clamp(k, 0.0, 1.0)
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def brighten(color, amount: int) -> tuple[int, int, int]:
    return tuple(min(255, c + amount) for c in color)


def lerp(a: float, b: float, k: float) -> float:
    return a + (b - a) * clamp(k, 0.0, 1.0)


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))
