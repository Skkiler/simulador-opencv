"""Enumerações centrais do domínio da simulação.

Este módulo fica livre de dependências externas para manter o domínio limpo.
"""
from enum import Enum


class ClasseReal(str, Enum):
    """Classe esperada da peça dentro do experimento."""

    CONFORME = "conforme"
    NAO_CONFORME = "nao_conforme"


class DecisaoInspecao(str, Enum):
    """Decisão tomada por um agente de inspeção."""

    APROVADA = "aprovada"
    REPROVADA = "reprovada"


class TipoDefeito(str, Enum):
    """Tipo simplificado de defeito/anomalia visual."""

    NENHUM = "nenhum"
    RISCO = "risco"
    AMASSADO = "amassado"
    MANCHA = "mancha"
    CONTAMINACAO = "contaminacao"
    DEFORMACAO = "deformacao"
    DESCONHECIDO = "desconhecido"


class EstadoCelula(str, Enum):
    """Estados lógicos da célula automatizada simulada."""

    ESPERA = "espera"
    ENTRADA = "entrada"
    PESAGEM = "pesagem"
    VISAO = "visao"
    DECISAO = "decisao"
    REJEICAO = "rejeicao"
    SAIDA = "saida"


class StatusHumano(str, Enum):
    """Status operacional do operador humano modelado."""

    FOCADO = "focado"
    EM_DUVIDA = "em_duvida"
    DISTRAIDO = "distraido"
    CANSADO = "cansado"
    RECUPERANDO = "recuperando"
