"""Entidades do domínio da inspeção.

As entidades descrevem o vocabulário técnico do relatório: peça, massa,
resultado visual, decisão automatizada, decisão humana e resumo comparativo.
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .enums import ClasseReal, DecisaoInspecao, StatusHumano, TipoDefeito
from .value_objects import AtributosGeometricos


@dataclass(slots=True)
class AmostraPeca:
    """Uma peça da sequência de inspeção.

    A imagem é real ou sintética; a massa pode ser simulada. A classe esperada
    funciona como gabarito da validação, não como entrada para o inspetor OpenCV.
    """

    id_peca: str
    caminho_imagem: Path
    classe_esperada: ClasseReal
    tipo_defeito: TipoDefeito = TipoDefeito.NENHUM
    origem: str = "desconhecida"
    massa_simulada_g: Optional[float] = None
    dificuldade_visual: float = 0.0
    status_catalogo: str = "catalogo"
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class ResultadoVisao:
    """Resultado produzido pelo módulo de visão computacional."""

    peca_detectada: bool
    furo_detectado: bool
    geometria_ok: bool
    integridade_ok: bool
    score_anomalia: float
    score_confianca: float
    atributos: AtributosGeometricos = field(default_factory=AtributosGeometricos)
    observacoes: List[str] = field(default_factory=list)
    metodo_segmentacao: str = "indefinido"
    tempo_processamento_s: float = 0.0
    falha_segmentacao: bool = False
    motivos_reprovacao: List[str] = field(default_factory=list)


@dataclass(slots=True)
class ResultadoMassa:
    """Resultado da estação de massa simulada."""

    massa_g: float
    massa_ok: bool
    limite_inferior_g: float
    limite_superior_g: float


@dataclass(slots=True)
class ResultadoInspecaoAutomatizada:
    """Resultado final da célula automatizada para uma peça."""

    id_peca: str
    classe_esperada: ClasseReal
    decisao: DecisaoInspecao
    resultado_visao: ResultadoVisao
    resultado_massa: ResultadoMassa
    tempo_total_s: float
    aprovado: bool
    etapas_tempos_s: Dict[str, float] = field(default_factory=dict)
    eventos: List[str] = field(default_factory=list)
    decisao_fisica: str = "indefinida"
    decisao_visual: str = "indefinida"
    decisao_logica: str = "indefinida"
    motivo_reprovacao: str = ""
    tags_relevantes: Dict[str, bool] = field(default_factory=dict)


@dataclass(slots=True)
class ResultadoInspecaoHumana:
    """Resultado produzido por um operador humano modelado."""

    id_peca: str
    nome_operador: str
    classe_esperada: ClasseReal
    decisao: DecisaoInspecao
    tempo_total_s: float
    status: StatusHumano
    confianca: float
    fadiga: float
    distracao: float
    duvida: float
    observacoes: List[str] = field(default_factory=list)
    dificuldade_percebida: float = 0.0
    motivo_erro: str = ""
    aprendizado: float = 0.0


@dataclass(slots=True)
class LinhaResultadoComparativo:
    """Linha tabular exportável para CSV/relatório."""

    id_peca: str
    classe_real: str
    tipo_defeito: str
    massa_g: float
    decisao_maquina: str
    decisao_humana_media: str
    tempo_maquina_s: float
    tempo_humano_medio_s: float
    score_anomalia: float
    score_confianca_maquina: float
    maquina_acertou: bool
    humanos_acertaram_media: bool
    motivo_reprovacao_maquina: str = ""
    decisao_fisica: str = ""
    decisao_visual: str = ""
    decisao_logica: str = ""


@dataclass(slots=True)
class SumarioDesempenho:
    """Resumo agregado de desempenho para um agente de inspeção."""

    nome_agente: str
    total: int
    acuracia: float
    precisao: float
    recall: float
    f1_score: float
    falsas_aprovacoes: int
    falsas_rejeicoes: int
    tempo_medio_s: float
    produtividade_pecas_h: float
    matriz_confusao: Dict[str, int] = field(default_factory=dict)
    tempo_mediana_s: float = 0.0
    tempo_p95_s: float = 0.0
    tempo_p99_s: float = 0.0
    pecas_min: float = 0.0
    custo_erro: float = 0.0
