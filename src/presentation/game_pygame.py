<<<<<<< HEAD
"""Interface arcade/pixel-art para demonstração do simulador A3.

Esta tela prioriza apresentação: composição limpa, cores sólidas, poucos textos
simultâneos e animação visual das esteiras. A lógica de inspeção existente é
preservada; esta revisão foca a experiência visual, a tela de briefing e o fluxo
mouse/teclado.
=======
"""Interface visual terminal/game-like para apresentação em seminário.

A tela é propositalmente minimalista: fundo escuro, tipografia de terminal,
formas simples e animações suaves. A interface apresenta a célula OpenCV à
esquerda, a bancada humana à direita e um log operacional detalhado na parte
inferior. Os resultados técnicos continuam sendo exportados em CSV/Markdown pela
CLI; a tela serve para demonstração visual do comportamento da simulação.
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
<<<<<<< HEAD
from typing import Callable
=======
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212

import pygame

from src.application.factory import montar_simulacao
<<<<<<< HEAD
from src.domain.entities import AmostraPeca, ResultadoInspecaoAutomatizada, ResultadoInspecaoHumana
from src.domain.enums import ClasseReal, DecisaoInspecao, StatusHumano
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor

W, H = 1280, 820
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
class MachineLane:
    idx: int
    item: AmostraPeca | None = None
    img: pygame.Surface | None = None
    res: ResultadoInspecaoAutomatizada | None = None
    stage: int = 0
    t: float = 0.0
    dur: float = 0.5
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
        self.screen = pygame.display.set_mode((W, H))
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
            pygame.display.flip()
        pygame.quit()

    def _events(self) -> None:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                self._key(e.key)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self._click(e.pos)

    def _key(self, key: int) -> None:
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
            and all(l.item is None for l in self.machine_lanes)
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
        free_ratio = sum(1 for l in self.machine_lanes if l.item is None) / max(1, len(self.machine_lanes))
        machine_interval = self.opc.intervalo
        if free_ratio > 0.70 and len(self.machine_waiting) < len(self.machine_lanes) + 2:
            machine_interval = max(0.65, self.opc.intervalo - 0.22)
        elif self.machine_waiting or free_ratio < 0.34:
            machine_interval = min(1.75, self.opc.intervalo + 0.28)

        # A origem continua recebendo peças em cadência estável. Se as baias
        # estiverem ocupadas, a peça entra em espera visual na esteira lateral.
        self._machine_feed += dt
        if self.idx_m < len(self.samples) and self._machine_feed >= machine_interval and len(self.machine_waiting) < 10:
            sample = self.samples[self.idx_m]
            self.idx_m += 1
            self._machine_feed = 0.0
            self.machine_waiting.append(sample)
            self.show(sample)

        for lane in self.machine_lanes:
            if lane.item is None and self.machine_waiting:
                sample = self.machine_waiting.pop(0)
                lane.item = sample
                lane.img = load_img(sample.caminho_imagem, (64, 64))
                lane.res = None
                lane.stage = 0
                lane.t = 0.0
                lane.dur = 0.75  # viagem controlada da origem até a baia de pesagem

            if lane.item is None:
                continue

            lane.t += dt
            if lane.t < lane.dur:
                continue
            if lane.stage == 0:
                # Viagem rápida da origem até a estação de pesagem.
                lane.stage = 1
                lane.t = 0.0
                lane.dur = 0.50  # pausa de pesagem
            elif lane.stage == 1:
                # Pesou: acelera até a câmera/foto.
                lane.stage = 2
                lane.t = 0.0
                lane.dur = 0.55
            elif lane.stage == 2:
                # Chegou à câmera: pausa curta para captura.
                lane.stage = 3
                lane.t = 0.0
                lane.dur = 0.30
            elif lane.stage == 3:
                # OpenCV real roda somente aqui. Após decidir, acelera para a saída.
                lane.res = self.engine.celula.processar(lane.item)
                lane.stage = 4
                lane.t = 0.0
                lane.dur = max(0.55, 0.42 + min(0.28, lane.res.resultado_visao.tempo_processamento_s * 2.0))
            else:
                self.score_m.add(lane.item.classe_esperada, lane.res.decisao, lane.res.tempo_total_s)
                lane.item = None
                lane.img = None
                lane.res = None
                lane.stage = 0
                lane.t = 0.0

    def update_humans(self, dt: float) -> None:
        free = sum(1 for h in self.humans if h.livre)
        free_ratio = free / max(1, len(self.humans))
        human_interval = self.opc.intervalo
        if free_ratio > 0.70 and len(self.human_waiting) < max(2, len(self.humans) // 2):
            human_interval = max(0.65, self.opc.intervalo - 0.22)
        elif self.human_waiting or free_ratio < 0.34:
            human_interval = min(1.85, self.opc.intervalo + 0.32)

        # Peças continuam chegando mesmo com todos os humanos ocupados. Elas
        # aguardam no alimentador até uma baia ficar livre.
        self._human_feed += dt
        if self.idx_h < len(self.samples) and self._human_feed >= human_interval and len(self.human_waiting) < 18:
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
        draw_panel(self.screen, 205, 52, 870, 680, BLUE, title="A3 ARCADE // CÉLULA VIRTUAL")
        center_text(self.screen, self.font_small, "SETAS/WASD AJUSTAM  •  ENTER AVANÇA  •  MOUSE CLICA", 640, 95, MUTED)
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
        center_text(self.screen, self.font_tiny, "DICA: use preparar-catalogo para uma fila com manifest.csv e imagens já rotuladas.", 640, 700, MUTED)

    def draw_briefing(self) -> None:
        draw_panel(self.screen, 105, 50, 1070, 685, PURPLE, title="BRIEFING VISUAL // COMO LER A SIMULAÇÃO")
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
        self.button(365, 660, 250, 52, "VOLTAR", lambda: setattr(self, "state", "menu"), DARK_GREY)
        self.button(665, 660, 250, 52, "INICIAR", self.start, GREEN)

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
            f"SPACE pausa  |  R menu  |  ESC sai  |  t={self.elapsed:05.1f}s  FPS={self.clock.get_fps():04.1f}",
            640,
            30,
            MUTED,
        )

        # Origem das peças nos cantos superiores.
        machine_origin = pygame.Rect(36, 76, 166, 166)
        human_origin = pygame.Rect(1078, 76, 166, 166)
        self.preview(machine_origin.x, machine_origin.y, "ORIGEM MÁQUINA")
        self.preview(human_origin.x, human_origin.y, "ORIGEM HUMANOS")

        # Placar: topo central-esquerdo e topo central-direito.
        self.score_card(246, 86, 280, self.score_m, "SCORE MÁQUINA", BLUE)
        self.score_card(754, 86, 280, self.score_h, "SCORE HUMANOS", PURPLE)

        # Quadros iguais, para máquina e humanos, independentemente da quantidade.
        machine_rect = pygame.Rect(34, 316, 560, 336)
        human_rect = pygame.Rect(686, 316, 560, 336)

        # Conexões vindas do quadro superior. Elas entram no coletor vertical de cada painel.
        self.origin_feed(machine_origin, machine_rect, BLUE)
        self.origin_feed(human_origin, human_rect, PURPLE)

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

        # Coletor vertical alinhado à saída do quadro de imagem.
        draw_conveyor_path(self.screen, [(trunk_x, top_y), (trunk_x, bottom_y)], self.elapsed, BLUE)
        self.draw_queue_on_path(self.machine_waiting[:5], [(trunk_x, top_y + 8), (trunk_x, bottom_y - 8)], BLUE, vertical=True)

        for lane_idx, lane in enumerate(self.machine_lanes):
            lane_y = y + 82 + lane_idx * ((h - 132) // max(1, lanes - 1)) if lanes > 1 else y + h // 2
            lane_start = (trunk_x, lane_y)
            lane_end = (x + w - 42, lane_y)
            draw_conveyor_path(self.screen, [lane_start, lane_end], self.elapsed + lane_idx * 0.8, BLUE)
            stations = [(x + 190, "PESO"), (x + 340, "FOTO"), (x + 490, "DEC")]
            for sx, label in stations:
                pygame.draw.line(self.screen, BLUE, (sx, lane_y - 42), (sx, lane_y + 46), 2)
                center_text(self.screen, self.font_tiny, label, sx, lane_y - 60, WHITE)

            if lane.item:
                progress = clamp(lane.t / max(lane.dur, 0.01), 0, 1)
                origin = pygame.Rect(36, 76, 166, 166)
                source = (origin.centerx, origin.bottom - 6)
                entry = (trunk_x, y + 42)
                lane_entry = (trunk_x, lane_y)
                if lane.stage == 0:
                    pts = [source, (source[0], entry[1]), entry, lane_entry, (stations[0][0] - 12, lane_y)]
                    px, py = path_point(pts, progress)
                elif lane.stage == 1:
                    px, py = stations[0][0] - 12, lane_y
                elif lane.stage == 2:
                    px, py = path_point([(stations[0][0] - 10, lane_y), (stations[1][0] - 12, lane_y)], progress)
                elif lane.stage == 3:
                    px, py = stations[1][0] - 12, lane_y
                else:
                    px, py = path_point([(stations[1][0] - 10, lane_y), (stations[2][0] - 12, lane_y), (lane_end[0] - 24, lane_y)], progress)
                ok = True if lane.res is None else lane.res.decisao == DecisaoInspecao.APROVADA
                piece(self.screen, int(px), int(py) - 12, ok, 24)
                center_text(self.screen, self.font_tiny, lane.item.id_peca[-6:], int(px) + 12, int(py) + 22, WHITE)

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

        # Coletor vertical à direita do quadro humano. A origem fica no topo
        # direito; a peça desce pelo coletor e entra na baia da direita para a esquerda.
        draw_conveyor_path(self.screen, [(trunk_x, top_y), (trunk_x, bottom_y)], self.elapsed, PURPLE)
        for row in range(lanes):
            yy = grid_top + row * row_gap
            draw_conveyor_path(self.screen, [(trunk_x, yy), (grid_left - 18, yy)], self.elapsed + row * 0.65, PURPLE)
            cols_in_row = min(3, max(0, count - row * 3))
            col_gap = (grid_right - grid_left) // 2 if cols_in_row > 1 else 0
            for col in range(cols_in_row):
                sx = grid_left + col * col_gap if cols_in_row > 1 else grid_left + (grid_right - grid_left) // 2
                pygame.draw.line(self.screen, PURPLE, (sx, yy - 22), (sx, yy + 16), 2)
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
        mouse = pygame.mouse.get_pos()
        rect = pygame.Rect(x, y, w, h)
        fill = brighten(color, 28) if rect.collidepoint(mouse) else color
        pygame.draw.rect(self.screen, fill, rect)
        pygame.draw.rect(self.screen, WHITE, rect, 2)
        center_text(self.screen, self.font_small, label, rect.centerx, rect.centery - 7, BLACK)
        self.buttons.append(ArcadeButton(rect, label, action, color))


def iniciar_interface_game(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> None:
    PixelSim(caminho_dataset, config).run()


def load_img(path: Path, size: tuple[int, int]) -> pygame.Surface:
=======
from src.domain.entities import ResultadoInspecaoAutomatizada, ResultadoInspecaoHumana
from src.domain.enums import DecisaoInspecao
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.metrics.basic_metrics_calculator import BasicMetricsCalculator

LARGURA, ALTURA = 1360, 900
FPS = 60

# Paleta terminal com contraste mais confortável.
PRETO = (5, 7, 11)
PRETO_2 = (11, 14, 21)
PRETO_3 = (17, 22, 31)
LINHA = (42, 50, 65)
TEXTO = (226, 230, 238)
TEXTO_FRACO = (132, 144, 166)
VERDE = (72, 211, 148)
VERDE_SUAVE = (42, 132, 94)
VERMELHO = (255, 101, 115)
AMARELO = (238, 199, 89)
AZUL = (102, 169, 255)
ROXO = (179, 137, 255)
CIANO = (95, 211, 224)
CINZA = (78, 87, 107)


@dataclass(slots=True)
class OpcoesGame:
    dificuldade: str = "medio"
    competencia: str = "alta"
    quantidade_pecas: int = 25
    velocidade_animacao: float = 1.0


@dataclass(slots=True)
class QuadroAtual:
    indice: int
    total: int
    id_peca: str
    imagem: pygame.Surface | None
    resultado_maquina: ResultadoInspecaoAutomatizada
    resultados_humanos: list[ResultadoInspecaoHumana]
    progresso: float = 0.0


class InterfaceGameA3:
    """Controlador de tela Pygame com menu inicial e simulação animada."""

    def __init__(self, caminho_dataset: Path, config: ConfiguracaoSimulacao):
        pygame.init()
        pygame.display.set_caption("Simulador A3 - Inspeção OpenCV vs Humanos")
        self.tela = pygame.display.set_mode((LARGURA, ALTURA))
        self.clock = pygame.time.Clock()
        self.fonte_titulo = pygame.font.SysFont("consolas", 28, bold=True)
        self.fonte = pygame.font.SysFont("consolas", 18)
        self.fonte_media = pygame.font.SysFont("consolas", 15)
        self.fonte_pequena = pygame.font.SysFont("consolas", 13)
        self.caminho_dataset = Path(caminho_dataset)
        self.config_base = config
        self.opcoes = OpcoesGame(quantidade_pecas=config.limite_amostras or 25)
        self.estado_tela = "menu"
        self.item_menu = 0
        self.executando = True
        self.pausado = False
        self.acumulador_s = 0.0
        self.intervalo_peca_s = 3.0
        self.quadro: QuadroAtual | None = None
        self.indice = 0
        self.amostras = []
        self.engine = None
        self.repo = None
        self.inspetor = None
        self.linhas = []
        self.log_eventos: list[str] = ["Sistema aguardando configuração inicial."]

    def executar(self) -> None:
        while self.executando:
            dt_s = self.clock.tick(FPS) / 1000.0
            self._tratar_eventos()
            if self.estado_tela == "menu":
                self._desenhar_menu()
            else:
                self._atualizar_simulacao(dt_s)
                self._desenhar_simulacao()
            pygame.display.flip()
        pygame.quit()

    def _tratar_eventos(self) -> None:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.executando = False
            elif evento.type == pygame.KEYDOWN:
                if self.estado_tela == "menu":
                    self._eventos_menu(evento)
                else:
                    self._eventos_simulacao(evento)

    def _eventos_menu(self, evento: pygame.event.Event) -> None:
        if evento.key in (pygame.K_ESCAPE, pygame.K_q):
            self.executando = False
        elif evento.key in (pygame.K_UP, pygame.K_w):
            self.item_menu = (self.item_menu - 1) % 4
        elif evento.key in (pygame.K_DOWN, pygame.K_s):
            self.item_menu = (self.item_menu + 1) % 4
        elif evento.key in (pygame.K_LEFT, pygame.K_a):
            self._alterar_opcao(-1)
        elif evento.key in (pygame.K_RIGHT, pygame.K_d):
            self._alterar_opcao(1)
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._iniciar_simulacao()

    def _eventos_simulacao(self, evento: pygame.event.Event) -> None:
        if evento.key in (pygame.K_ESCAPE, pygame.K_q):
            self.executando = False
        elif evento.key == pygame.K_SPACE:
            self.pausado = not self.pausado
            self._registrar(f"controle: simulação {'pausada' if self.pausado else 'retomada'}")
        elif evento.key == pygame.K_RIGHT:
            self.acumulador_s = self.intervalo_peca_s
        elif evento.key == pygame.K_r:
            self.estado_tela = "menu"
            self._registrar("controle: retorno ao menu para nova configuração")

    def _alterar_opcao(self, direcao: int) -> None:
        dificuldades = ["facil", "medio", "dificil"]
        competencias = ["media", "alta", "elite"]
        if self.item_menu == 0:
            i = dificuldades.index(self.opcoes.dificuldade)
            self.opcoes.dificuldade = dificuldades[(i + direcao) % len(dificuldades)]
        elif self.item_menu == 1:
            i = competencias.index(self.opcoes.competencia)
            self.opcoes.competencia = competencias[(i + direcao) % len(competencias)]
        elif self.item_menu == 2:
            self.opcoes.quantidade_pecas = max(5, min(200, self.opcoes.quantidade_pecas + direcao * 5))
        elif self.item_menu == 3:
            self.opcoes.velocidade_animacao = max(0.5, min(2.5, round(self.opcoes.velocidade_animacao + direcao * 0.1, 1)))

    def _iniciar_simulacao(self) -> None:
        config = ConfiguracaoSimulacao(
            semente=self.config_base.semente,
            limite_amostras=self.opcoes.quantidade_pecas,
            dificuldade=self.opcoes.dificuldade,
            competencia_humana=self.opcoes.competencia,
            classe_positiva=self.config_base.classe_positiva,
            massa=self.config_base.massa,
            tempos_maquina=self.config_base.tempos_maquina,
        )
        self.engine, self.repo, self.inspetor = montar_simulacao(self.caminho_dataset, config)
        self.amostras = self.repo.listar_amostras(limite=self.opcoes.quantidade_pecas)
        self.indice = 0
        self.quadro = None
        self.linhas = []
        self.acumulador_s = self.intervalo_peca_s
        self.pausado = False
        self.estado_tela = "simulacao"
        self.log_eventos = [
            f"configuração: dificuldade={self.opcoes.dificuldade}, humanos={self.opcoes.competencia}, peças={len(self.amostras)}",
            f"visão: perfil calibrado com {getattr(self.inspetor.perfil, 'total_amostras_calibracao', 0)} amostras conformes",
        ]

    def _atualizar_simulacao(self, dt_s: float) -> None:
        if not self.pausado:
            self.acumulador_s += dt_s * self.opcoes.velocidade_animacao
        if self.quadro:
            self.quadro.progresso = max(0.0, min(1.0, self.acumulador_s / self.intervalo_peca_s))
        if not self.pausado and self.acumulador_s >= self.intervalo_peca_s and self.indice < len(self.amostras):
            self._processar_proxima_peca()
            self.acumulador_s = 0.0

    def _processar_proxima_peca(self) -> None:
        if not self.engine:
            return
        amostra = self.amostras[self.indice]
        resultado_maquina = self.engine.celula.processar(amostra)
        resultados_humanos = [op.inspecionar(amostra) for op in self.engine.operadores]
        linha = self.engine._linha(amostra, resultado_maquina, resultados_humanos)  # uso controlado para apresentação.
        self.linhas.append(linha)
        imagem = _carregar_imagem_pygame(amostra.caminho_imagem, (150, 150))
        self.quadro = QuadroAtual(
            indice=self.indice + 1,
            total=len(self.amostras),
            id_peca=amostra.id_peca,
            imagem=imagem,
            resultado_maquina=resultado_maquina,
            resultados_humanos=resultados_humanos,
            progresso=0.0,
        )
        self.indice += 1
        v = resultado_maquina.resultado_visao
        self._registrar(
            f"{linha.id_peca}: real={linha.classe_real}/{linha.tipo_defeito} | máquina={linha.decisao_maquina} | humanos={linha.decisao_humana_media}"
        )
        self._registrar(
            f"visão: anomalia={v.score_anomalia:.3f}, conf={v.score_confianca:.0%}, geo={v.geometria_ok}, integ={v.integridade_ok}, furo={v.furo_detectado}"
        )
        if v.observacoes:
            self._registrar("obs: " + "; ".join(v.observacoes)[:140])
        htxt = ", ".join(f"{h.nome_operador}:{h.decisao.value}/{h.status.value}/conf{h.confianca:.0%}" for h in resultados_humanos)
        self._registrar("humanos: " + htxt[:150])

    def _registrar(self, texto: str) -> None:
        self.log_eventos.append(texto)
        self.log_eventos = self.log_eventos[-12:]

    def _desenhar_menu(self) -> None:
        self.tela.fill(PRETO)
        _texto(self.tela, self.fonte_titulo, "SIMULADOR A3 // CONFIGURAÇÃO INICIAL", 48, 42, VERDE)
        _texto(self.tela, self.fonte, "↑/↓ seleciona  ·  ←/→ ajusta  ·  ENTER inicia  ·  ESC sai", 50, 82, TEXTO_FRACO)
        opcoes = [
            ("Dificuldade da simulação", self.opcoes.dificuldade.upper(), "controla ruído visual, deformações e massa fora da faixa"),
            ("Competência humana", self.opcoes.competencia.upper(), "altera habilidade, resistência ao cansaço e chance de distração"),
            ("Quantidade de peças", str(self.opcoes.quantidade_pecas), "número de amostras processadas na apresentação"),
            ("Velocidade visual", f"{self.opcoes.velocidade_animacao:.1f}x", "altera apenas animação, não altera métricas técnicas"),
        ]
        y = 158
        for i, (nome, valor, descricao) in enumerate(opcoes):
            selecionado = i == self.item_menu
            cor = AMARELO if selecionado else TEXTO
            _texto(self.tela, self.fonte, f"{'>' if selecionado else ' '} {nome:<28} :: {valor}", 86, y, cor)
            _texto(self.tela, self.fonte_pequena, descricao, 118, y + 26, TEXTO_FRACO)
            y += 82
        _linha_terminal(self.tela, 48, 548, 1260)
        _texto(self.tela, self.fonte, "LEITURA TÉCNICA", 48, 578, CIANO)
        _texto(self.tela, self.fonte_pequena, "A máquina usa massa simulada + OpenCV + regras geométricas calibradas com peças conformes.", 48, 608, TEXTO_FRACO)
        _texto(self.tela, self.fonte_pequena, "Os humanos são competentes, mas sofrem variação por dúvida, distração, fadiga e sutileza do defeito.", 48, 632, TEXTO_FRACO)
        _texto(self.tela, self.fonte_pequena, "Use a opção DIFÍCIL apenas quando quiser mostrar estresse maior sobre imagem, massa e bancada humana.", 48, 656, TEXTO_FRACO)
        _texto(self.tela, self.fonte, "ENTER inicia a simulação visual", 48, 728, VERDE)

    def _desenhar_simulacao(self) -> None:
        self.tela.fill(PRETO)
        total = len(self.amostras)
        idx = self.quadro.indice if self.quadro else 0
        status = "PAUSA" if self.pausado else "EXEC"
        _texto(self.tela, self.fonte_titulo, "A3 // ESTEIRA OPENCV  VS  BANCADA HUMANA", 30, 20, VERDE)
        _texto(self.tela, self.fonte_media, f"{status} | peça {idx}/{total} | dificuldade {self.opcoes.dificuldade} | humanos {self.opcoes.competencia} | ESPAÇO pausa | → avança | R menu", 32, 56, TEXTO_FRACO)
        _linha_terminal(self.tela, 30, 88, 1300)
        self._desenhar_maquina(28, 112, 730, 365)
        self._desenhar_humanos(785, 112, 540, 365)
        self._desenhar_placar(30, 506, 1300, 114)
        self._desenhar_log(30, 650, 1300, 205)

    def _desenhar_maquina(self, x: int, y: int, w: int, h: int) -> None:
        _texto(self.tela, self.fonte, "// CÉLULA AUTOMATIZADA OPEN CV", x, y, AZUL)
        linha_y = y + 258
        _desenhar_esteira(self.tela, x, linha_y, w - 20, ticks=pygame.time.get_ticks(), cor_base=PRETO_2)
        estacoes = [(x + 20, "entrada"), (x + 196, "massa"), (x + 382, "visão"), (x + 570, "decisão")]
        for sx, nome in estacoes:
            _texto(self.tela, self.fonte_pequena, nome.upper(), sx, linha_y - 32, TEXTO_FRACO)
            pygame.draw.line(self.tela, LINHA, (sx + 34, linha_y - 10), (sx + 34, linha_y + 46), 1)
        if not self.quadro:
            _texto(self.tela, self.fonte, "aguardando primeira peça...", x + 26, y + 75, TEXTO_FRACO)
            return

        q = self.quadro
        auto = q.resultado_maquina
        px = int((x + 12) + (w - 105) * _ease(q.progresso))
        _desenhar_peca_sprite(self.tela, px, linha_y + 15, 25, auto.decisao == DecisaoInspecao.APROVADA)
        if q.imagem:
            self.tela.blit(q.imagem, (x + 30, y + 55))
            pygame.draw.rect(self.tela, LINHA, (x + 30, y + 55, 150, 150), 1)
        info_x = x + 210
        cor_dec = VERDE if auto.decisao == DecisaoInspecao.APROVADA else VERMELHO
        v = auto.resultado_visao
        attrs = v.atributos
        _texto(self.tela, self.fonte, f"peça: {q.id_peca[:38]}", info_x, y + 55, TEXTO)
        _texto(self.tela, self.fonte, f"decisão: {auto.decisao.value.upper()}", info_x, y + 82, cor_dec)
        _texto(self.tela, self.fonte_media, f"massa: {auto.resultado_massa.massa_g:.2f} g | ok={auto.resultado_massa.massa_ok}", info_x, y + 112, TEXTO)
        _texto(self.tela, self.fonte_media, f"anomalia={v.score_anomalia:.3f}  confiança={v.score_confianca:.0%}", info_x, y + 138, AMARELO)
        _texto(self.tela, self.fonte_media, f"geo={v.geometria_ok}  integ={v.integridade_ok}  furo={v.furo_detectado}", info_x, y + 164, CIANO)
        _texto(self.tela, self.fonte_pequena, f"área={attrs.area_externa:.0f}  solidez={attrs.solidez:.2f}  bordas={attrs.densidade_bordas:.3f}", info_x, y + 191, TEXTO_FRACO)
        _texto(self.tela, self.fonte_pequena, f"tempo={auto.tempo_total_s:.2f}s  etapas: transp {auto.etapas_tempos_s.get('transporte',0):.2f}s · visão {auto.etapas_tempos_s.get('processamento',0):.2f}s", info_x, y + 214, TEXTO_FRACO)

    def _desenhar_humanos(self, x: int, y: int, w: int, h: int) -> None:
        _texto(self.tela, self.fonte, "// BANCADA HUMANA MODELADA", x, y, AMARELO)
        if not self.quadro:
            _texto(self.tela, self.fonte, "operadores aguardando peça...", x + 4, y + 76, TEXTO_FRACO)
            return
        q = self.quadro
        base_y = y + 45
        for i, humano in enumerate(q.resultados_humanos):
            lane_y = base_y + i * 104
            cor_status = _cor_status(humano.status.value)
            _desenhar_avatar(self.tela, x + 6, lane_y + 5, cor_status)
            _texto(self.tela, self.fonte, humano.nome_operador, x + 62, lane_y + 4, TEXTO)
            cor_dec = VERDE if humano.decisao == DecisaoInspecao.APROVADA else VERMELHO
            _texto(self.tela, self.fonte_pequena, f"status={humano.status.value} | conf={humano.confianca:.0%}", x + 62, lane_y + 30, AMARELO)
            _texto(self.tela, self.fonte_pequena, f"decisão={humano.decisao.value} | tempo={humano.tempo_total_s:.2f}s", x + 62, lane_y + 52, cor_dec)
            _mini_barra(self.tela, x + 62, lane_y + 75, 176, 6, humano.confianca, VERDE)
            esteira_x = x + 268
            _texto(self.tela, self.fonte_pequena, f"fadiga {humano.fadiga:.0%}  dúvida {humano.duvida:.0%}  distração {humano.distracao:.0%}", esteira_x, lane_y + 3, TEXTO_FRACO)
            _desenhar_esteira(self.tela, esteira_x, lane_y + 42, 245, ticks=pygame.time.get_ticks() + i * 160, altura=30, cor_base=PRETO_2)
            progresso = _ease(min(1.0, q.progresso * (1.03 + i * 0.05)))
            px = int(esteira_x + 8 + progresso * 198)
            _desenhar_peca_sprite(self.tela, px, lane_y + 46, 19, humano.decisao == DecisaoInspecao.APROVADA)

    def _desenhar_placar(self, x: int, y: int, w: int, h: int) -> None:
        _linha_terminal(self.tela, x, y, w)
        _texto(self.tela, self.fonte, "// PLACAR E MÉTRICAS PARCIAIS", x, y + 18, ROXO)
        if not self.linhas:
            _texto(self.tela, self.fonte_media, "Sem peças processadas.", x, y + 56, TEXTO_FRACO)
            return
        calc = BasicMetricsCalculator()
        m = calc.calcular(self.linhas, "maquina")
        hsum = calc.calcular(self.linhas, "humanos")
        _texto(self.tela, self.fonte_media, f"MÁQUINA  acc={m.acuracia:.1%}  F1={m.f1_score:.1%}  falsa_aprov={m.falsas_aprovacoes}  falsa_rej={m.falsas_rejeicoes}", x + 10, y + 55, AZUL)
        _texto(self.tela, self.fonte_media, f"HUMANOS  acc={hsum.acuracia:.1%}  F1={hsum.f1_score:.1%}  falsa_aprov={hsum.falsas_aprovacoes}  falsa_rej={hsum.falsas_rejeicoes}", x + 10, y + 82, AMARELO)
        _texto(self.tela, self.fonte_media, f"prod. máquina {m.produtividade_pecas_h:.0f} peças/h", x + 540, y + 55, TEXTO)
        _texto(self.tela, self.fonte_media, f"prod. humanos {hsum.produtividade_pecas_h:.0f} peças/h", x + 540, y + 82, TEXTO)
        _texto(self.tela, self.fonte_pequena, "falsa aprovação = não conforme liberada", x + 900, y + 55, VERMELHO)
        _texto(self.tela, self.fonte_pequena, "falsa rejeição = conforme descartada", x + 900, y + 82, TEXTO_FRACO)

    def _desenhar_log(self, x: int, y: int, w: int, h: int) -> None:
        _linha_terminal(self.tela, x, y, w)
        _texto(self.tela, self.fonte, "// LOG OPERACIONAL DETALHADO", x, y + 18, VERDE)
        visiveis = self.log_eventos[-8:]
        for i, item in enumerate(visiveis):
            cor = TEXTO_FRACO if not item.startswith("obs:") else AMARELO
            _texto(self.tela, self.fonte_pequena, f"{i + 1:02d}> {item[:170]}", x + 8, y + 50 + i * 20, cor)


def iniciar_interface_game(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> None:
    InterfaceGameA3(caminho_dataset, config).executar()


def _carregar_imagem_pygame(caminho: Path, tamanho: tuple[int, int]) -> pygame.Surface:
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
    try:
        return pygame.transform.scale(pygame.image.load(str(path)).convert(), size)
    except Exception:
<<<<<<< HEAD
        surf = pygame.Surface(size)
        surf.fill(DARK_GREY)
        return surf


def txt(surf: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int, color=WHITE) -> None:
    surf.blit(font.render(str(text), False, color), (x, y))


def center_text(surf: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int, color=WHITE) -> None:
    img = font.render(str(text), False, color)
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
    offset = int((t * 55) % 32)
    for d in range(-offset, length, 32):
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
    head = pygame.Rect(x + int(s * 0.30), y, int(s * 1.35), int(s * 0.58))
    body = pygame.Rect(x + int(s * 0.45), y + int(s * 0.72), int(s * 1.02), int(s * 1.58))
    base = pygame.Rect(x + int(s * 0.36), y + int(s * 2.38), int(s * 1.20), max(3, int(s * 0.16)))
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
=======
        surf = pygame.Surface(tamanho)
        surf.fill(PRETO_3)
        return surf


def _texto(surf: pygame.Surface, fonte: pygame.font.Font, texto: str, x: int, y: int, cor=TEXTO) -> None:
    surf.blit(fonte.render(str(texto), True, cor), (x, y))


def _linha_terminal(surf: pygame.Surface, x: int, y: int, w: int) -> None:
    pygame.draw.line(surf, LINHA, (x, y), (x + w, y), 1)


def _mini_barra(surf: pygame.Surface, x: int, y: int, w: int, h: int, valor: float, cor) -> None:
    valor = max(0.0, min(1.0, valor))
    pygame.draw.rect(surf, PRETO_3, (x, y, w, h), border_radius=2)
    pygame.draw.rect(surf, cor, (x, y, int(w * valor), h), border_radius=2)


def _desenhar_esteira(surf: pygame.Surface, x: int, y: int, w: int, ticks: int, altura: int = 40, cor_base=PRETO_2) -> None:
    pygame.draw.rect(surf, cor_base, (x, y, w, altura), border_radius=2)
    offset = (ticks // 40) % 30
    for px in range(x - offset, x + w, 30):
        pygame.draw.rect(surf, (43, 49, 63), (px, y + 5, 15, altura - 10), border_radius=2)
    pygame.draw.line(surf, LINHA, (x, y), (x + w, y), 1)
    pygame.draw.line(surf, LINHA, (x, y + altura), (x + w, y + altura), 1)


def _desenhar_peca_sprite(surf: pygame.Surface, x: int, y: int, tamanho: int, aprovada: bool) -> None:
    import math

    cor = VERDE if aprovada else VERMELHO
    centro = (x + tamanho // 2, y + tamanho // 2)
    pontos = []
    for i in range(6):
        ang = math.pi / 6 + i * math.pi / 3
        pontos.append((int(centro[0] + tamanho * 0.55 * math.cos(ang)), int(centro[1] + tamanho * 0.55 * math.sin(ang))))
    pygame.draw.polygon(surf, cor, pontos)
    pygame.draw.circle(surf, PRETO, centro, max(3, tamanho // 4))
    pygame.draw.circle(surf, TEXTO_FRACO, centro, max(4, tamanho // 4), 1)


def _desenhar_avatar(surf: pygame.Surface, x: int, y: int, cor) -> None:
    """Desenha operador genérico e monocromático, sem tom de pele."""
    pygame.draw.rect(surf, cor, (x + 11, y + 28, 30, 32), border_radius=2)
    pygame.draw.rect(surf, cor, (x + 15, y + 9, 22, 18), border_radius=2)
    pygame.draw.rect(surf, cor, (x + 7, y + 61, 38, 4), border_radius=1)
    pygame.draw.rect(surf, PRETO, (x + 20, y + 17, 3, 3))
    pygame.draw.rect(surf, PRETO, (x + 30, y + 17, 3, 3))


def _cor_status(status: str):
    if status == "focado":
        return VERDE
    if status == "em_duvida":
        return AMARELO
    if status == "distraido":
        return VERMELHO
    return ROXO


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
