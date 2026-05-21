"""Modelo humano parametrizado e conservador para inspeção visual."""
from __future__ import annotations
import random
from dataclasses import dataclass
from src.domain.entities import AmostraPeca, ResultadoInspecaoHumana
from src.domain.enums import ClasseReal, DecisaoInspecao, StatusHumano, TipoDefeito
from src.domain.value_objects import ParametrosHumanos
from src.interfaces.inspectors import InspetorHumano


@dataclass(slots=True)
class EstadoInternoHumano:
    pecas_processadas: int = 0
    fadiga: float = 0.0
    cooldown_recuperacao_s: float = 0.0


class HumanOperatorModel(InspetorHumano):
    def __init__(self, parametros: ParametrosHumanos, semente: int = 42):
        self.parametros = parametros
        self.rng = random.Random(semente)
        self.estado = EstadoInternoHumano()

    def recuperar(self, dt_s: float) -> None:
        self.estado.cooldown_recuperacao_s += max(0.0, dt_s)
        if self.estado.cooldown_recuperacao_s < 0.5:
            return
        self.estado.cooldown_recuperacao_s = 0.0
        chance = min(0.85, 0.10 + self.estado.fadiga * 0.70)
        if self.rng.random() < chance:
            perda = self.parametros.taxa_recuperacao_evento * self.rng.uniform(0.75, 1.35)
            self.estado.fadiga = max(0.0, self.estado.fadiga - perda)

    def inspecionar(self, amostra: AmostraPeca) -> ResultadoInspecaoHumana:
        self.estado.pecas_processadas += 1
        ganho_fadiga = self.parametros.taxa_fadiga_por_peca * (1.0 - self.parametros.resistencia_cansaco * 0.45)
        ganho_fadiga *= self.rng.uniform(0.75, 1.30)
        self.estado.fadiga = min(1.0, self.estado.fadiga + ganho_fadiga)
        dificuldade = self._dificuldade(amostra)
        distracao = min(0.45, self.parametros.prob_distracao_base + self.estado.fadiga * 0.10 + dificuldade * 0.025)
        duvida = min(0.58, self.parametros.prob_duvida_base + dificuldade * 0.18 + self.estado.fadiga * 0.10)
        status = self._status(distracao, duvida)
        prob_acerto = self._prob_acerto(amostra, dificuldade, distracao, duvida)
        acertou = self.rng.random() < prob_acerto
        correta = DecisaoInspecao.APROVADA if amostra.classe_esperada == ClasseReal.CONFORME else DecisaoInspecao.REPROVADA
        errada = DecisaoInspecao.REPROVADA if correta == DecisaoInspecao.APROVADA else DecisaoInspecao.APROVADA
        decisao = correta if acertou else errada
        tempo = self._tempo(status, dificuldade)
        confianca = max(0.05, min(0.99, prob_acerto - duvida*0.18 - distracao*0.12 + self.rng.uniform(-0.025, 0.025)))
        obs = []
        if status == StatusHumano.EM_DUVIDA: obs.append("Dúvida por defeito sutil/critério múltiplo.")
        if status == StatusHumano.DISTRAIDO: obs.append("Distração breve durante tarefa repetitiva.")
        if status == StatusHumano.CANSADO: obs.append("Fadiga acumulada elevou tempo e reduziu confiança.")
        return ResultadoInspecaoHumana(amostra.id_peca, self.parametros.nome, amostra.classe_esperada, decisao, tempo, status, round(confianca,4), round(self.estado.fadiga,4), round(distracao,4), round(duvida,4), obs, round(dificuldade,4))

    def _status(self, distracao: float, duvida: float) -> StatusHumano:
        if self.estado.fadiga > 0.78 and self.rng.random() < 0.55:
            return StatusHumano.CANSADO
        r = self.rng.random()
        if r < distracao: return StatusHumano.DISTRAIDO
        if r < distracao + duvida: return StatusHumano.EM_DUVIDA
        return StatusHumano.FOCADO

    def _dificuldade(self, amostra: AmostraPeca) -> float:
        base = {TipoDefeito.NENHUM:0.14, TipoDefeito.RISCO:0.48, TipoDefeito.MANCHA:0.42, TipoDefeito.AMASSADO:0.40, TipoDefeito.DEFORMACAO:0.45, TipoDefeito.CONTAMINACAO:0.50}.get(amostra.tipo_defeito,0.55)
        return max(0.05, min(1.0, base*0.70 + amostra.dificuldade_visual*0.30))

    def _prob_acerto(self, amostra: AmostraPeca, dificuldade: float, distracao: float, duvida: float) -> float:
        habilidade = self.parametros.habilidade_visual*0.62 + self.parametros.habilidade_metrica*0.38
        penalidade = dificuldade*(1.0-self.parametros.sensibilidade_defeito_sutil)*0.70 + self.estado.fadiga*0.15 + distracao*0.34 + duvida*0.15
        if amostra.classe_esperada == ClasseReal.CONFORME:
            penalidade *= 0.62
        return max(0.60, min(0.995, habilidade - penalidade))

    def _tempo(self, status: StatusHumano, dificuldade: float) -> float:
        p = self.parametros
        total = self.rng.uniform(*p.tempo_massa_s) + self.rng.uniform(*p.tempo_geometria_s) + self.rng.uniform(*p.tempo_visual_s)
        mult = 1.0 + dificuldade*0.22 + self.estado.fadiga*0.22
        if status == StatusHumano.EM_DUVIDA: mult += 0.24
        elif status == StatusHumano.DISTRAIDO: mult += 0.18
        elif status == StatusHumano.CANSADO: mult += 0.25
        return round(max(p.tempo_minimo_total_s, total*mult), 4)
