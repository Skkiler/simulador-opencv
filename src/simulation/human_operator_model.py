"""Modelo humano parametrizado para inspeção visual.

O operador continua sendo tratado como competente. A variabilidade vem de carga
de tarefa, fadiga, dúvida, distrações breves e sutileza do defeito. A evolução é
conservadora para apresentação acadêmica: não transforma humanos em caricatura,
mas mostra efeitos acumulativos plausíveis em trabalho repetitivo.
"""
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
    sequencia_duvidas: int = 0
    aprendizagem: float = 0.0
    pausas_recuperacao: int = 0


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
        # Recuperação discreta: chance mínima de 10%, crescendo com fadiga.
        chance = min(0.82, 0.10 + self.estado.fadiga * 0.72)
        if self.rng.random() < chance:
            experiencia = self.parametros.resistencia_cansaco
            perda = self.parametros.taxa_recuperacao_evento * self.rng.uniform(0.70, 1.45) * (0.85 + experiencia * 0.25)
            self.estado.fadiga = max(0.0, self.estado.fadiga - perda)
            self.estado.sequencia_duvidas = max(0, self.estado.sequencia_duvidas - 1)
            self.estado.pausas_recuperacao += 1

    def inspecionar(self, amostra: AmostraPeca) -> ResultadoInspecaoHumana:
        self.estado.pecas_processadas += 1
        dificuldade = self._dificuldade(amostra)
        self._acumular_fadiga(dificuldade)
        # Aprendizagem conservadora: melhora leitura de padrões repetidos sem eliminar fadiga.
        self.estado.aprendizagem = min(0.16, self.estado.aprendizagem + 0.0025 * self.parametros.resistencia_cansaco)
        distracao = min(0.38, self.parametros.prob_distracao_base + self.estado.fadiga * 0.075 + dificuldade * 0.018)
        duvida = min(0.52, self.parametros.prob_duvida_base + dificuldade * 0.155 + self.estado.fadiga * 0.090 + self.estado.sequencia_duvidas * 0.012)
        status = self._status(distracao, duvida)
        if status == StatusHumano.EM_DUVIDA:
            self.estado.sequencia_duvidas = min(4, self.estado.sequencia_duvidas + 1)
        elif status == StatusHumano.FOCADO:
            self.estado.sequencia_duvidas = max(0, self.estado.sequencia_duvidas - 1)

        prob_acerto = self._prob_acerto(amostra, dificuldade, distracao, duvida)
        acertou = self.rng.random() < prob_acerto
        correta = DecisaoInspecao.APROVADA if amostra.classe_esperada == ClasseReal.CONFORME else DecisaoInspecao.REPROVADA
        errada = DecisaoInspecao.REPROVADA if correta == DecisaoInspecao.APROVADA else DecisaoInspecao.APROVADA
        decisao = correta if acertou else errada
        motivo_erro = "" if acertou else self._motivo_erro(amostra, status, dificuldade, distracao, duvida)
        tempo = self._tempo(status, dificuldade)
        confianca = max(0.05, min(0.99, prob_acerto - duvida * 0.16 - distracao * 0.10 + self.rng.uniform(-0.02, 0.02)))
        obs = []
        if status == StatusHumano.EM_DUVIDA:
            obs.append("Dúvida por defeito sutil ou múltiplos critérios de aceitação.")
        if status == StatusHumano.DISTRAIDO:
            obs.append("Distração breve em tarefa repetitiva.")
        if status == StatusHumano.CANSADO:
            obs.append("Fadiga acumulada elevou tempo de análise e reduziu confiança.")
        return ResultadoInspecaoHumana(
            amostra.id_peca,
            self.parametros.nome,
            amostra.classe_esperada,
            decisao,
            tempo,
            status,
            round(confianca, 4),
            round(self.estado.fadiga, 4),
            round(distracao, 4),
            round(duvida, 4),
            obs,
            round(dificuldade, 4),
            motivo_erro,
            round(self.estado.aprendizagem, 4),
        )

    def _acumular_fadiga(self, dificuldade: float) -> None:
        experiencia = self.parametros.resistencia_cansaco
        ganho = self.parametros.taxa_fadiga_por_peca * (1.05 - experiencia * 0.50)
        ganho *= 1.0 + dificuldade * 0.18
        ganho *= self.rng.uniform(0.72, 1.22)
        self.estado.fadiga = min(1.0, self.estado.fadiga + ganho)

    def _status(self, distracao: float, duvida: float) -> StatusHumano:
        if self.estado.fadiga > 0.82 and self.rng.random() < 0.45:
            return StatusHumano.CANSADO
        r = self.rng.random()
        if r < distracao:
            return StatusHumano.DISTRAIDO
        if r < distracao + duvida:
            return StatusHumano.EM_DUVIDA
        return StatusHumano.FOCADO

    def _dificuldade(self, amostra: AmostraPeca) -> float:
        base = {
            TipoDefeito.NENHUM: 0.13,
            TipoDefeito.RISCO: 0.50,
            TipoDefeito.MANCHA: 0.44,
            TipoDefeito.AMASSADO: 0.42,
            TipoDefeito.DEFORMACAO: 0.48,
            TipoDefeito.CONTAMINACAO: 0.52,
        }.get(amostra.tipo_defeito, 0.56)
        return max(0.05, min(1.0, base * 0.66 + amostra.dificuldade_visual * 0.34))

    def _prob_acerto(self, amostra: AmostraPeca, dificuldade: float, distracao: float, duvida: float) -> float:
        habilidade = self.parametros.habilidade_visual * 0.64 + self.parametros.habilidade_metrica * 0.36
        sutileza = dificuldade * (1.0 - self.parametros.sensibilidade_defeito_sutil) * 0.68
        carga = self.estado.fadiga * 0.125 + distracao * 0.28 + duvida * 0.125
        penalidade = sutileza + carga
        if amostra.classe_esperada == ClasseReal.CONFORME:
            penalidade *= 0.60
        return max(0.62, min(0.995, habilidade + self.estado.aprendizagem - penalidade))

    def _motivo_erro(self, amostra: AmostraPeca, status: StatusHumano, dificuldade: float, distracao: float, duvida: float) -> str:
        if status == StatusHumano.CANSADO or self.estado.fadiga > 0.72:
            return "erro_fadiga"
        if status == StatusHumano.DISTRAIDO or distracao > 0.18:
            return "erro_pressa"
        if status == StatusHumano.EM_DUVIDA or duvida > 0.30:
            return "erro_duvida"
        if dificuldade > 0.62 and amostra.tipo_defeito != TipoDefeito.NENHUM:
            return "erro_superficial"
        if amostra.tipo_defeito in {TipoDefeito.AMASSADO, TipoDefeito.DEFORMACAO}:
            return "erro_geometrico"
        if amostra.tipo_defeito == TipoDefeito.CONTAMINACAO:
            return "erro_massa"
        if amostra.tipo_defeito == TipoDefeito.NENHUM:
            return "erro_conservador"
        return "erro_pressa"

    def _tempo(self, status: StatusHumano, dificuldade: float) -> float:
        p = self.parametros
        total = self.rng.uniform(*p.tempo_massa_s) + self.rng.uniform(*p.tempo_geometria_s) + self.rng.uniform(*p.tempo_visual_s)
        mult = 1.0 + dificuldade * 0.19 + self.estado.fadiga * 0.18
        if status == StatusHumano.EM_DUVIDA:
            mult += 0.18
        elif status == StatusHumano.DISTRAIDO:
            mult += 0.13
        elif status == StatusHumano.CANSADO:
            mult += 0.21
        return round(max(p.tempo_minimo_total_s, total * mult), 4)
