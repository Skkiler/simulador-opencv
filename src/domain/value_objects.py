"""Objetos de valor usados pelo simulador."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Tuple


@dataclass(slots=True)
class AtributosGeometricos:
    area_externa: float = 0.0
    area_interna: float = 0.0
    razao_area_vazada: float = 0.0
    perimetro: float = 0.0
    circularidade: float = 0.0
    proporcao_caixa: float = 0.0
    centroide_x: float = 0.0
    centroide_y: float = 0.0
    media_intensidade: float = 0.0
    desvio_intensidade: float = 0.0
    quantidade_furos: int = 0
    area_bbox: float = 0.0
    largura_px: float = 0.0
    altura_px: float = 0.0
    diametro_equivalente_px: float = 0.0
    solidez: float = 0.0
    extensao: float = 0.0
    deformacao_contorno: float = 0.0
    densidade_bordas: float = 0.0
    contraste_local: float = 0.0
    assimetria_horizontal: float = 0.0
    score_textura: float = 0.0
    linearidade_riscos: float = 0.0
    razao_contorno_hull: float = 0.0
    escurecimento_local: float = 0.0
    cauda_escura: float = 0.0
    anomalia_setorial: float = 0.0
    mancha_local: float = 0.0
    risco_local: float = 0.0
    anomalia_cor_local: float = 0.0
    cauda_cor: float = 0.0

    def como_dict(self) -> Dict[str, float]:
        return {
            "area_externa": self.area_externa,
            "area_interna": self.area_interna,
            "razao_area_vazada": self.razao_area_vazada,
            "perimetro": self.perimetro,
            "circularidade": self.circularidade,
            "proporcao_caixa": self.proporcao_caixa,
            "centroide_x": self.centroide_x,
            "centroide_y": self.centroide_y,
            "media_intensidade": self.media_intensidade,
            "desvio_intensidade": self.desvio_intensidade,
            "quantidade_furos": float(self.quantidade_furos),
            "area_bbox": self.area_bbox,
            "largura_px": self.largura_px,
            "altura_px": self.altura_px,
            "diametro_equivalente_px": self.diametro_equivalente_px,
            "solidez": self.solidez,
            "extensao": self.extensao,
            "deformacao_contorno": self.deformacao_contorno,
            "densidade_bordas": self.densidade_bordas,
            "contraste_local": self.contraste_local,
            "assimetria_horizontal": self.assimetria_horizontal,
            "score_textura": self.score_textura,
            "linearidade_riscos": self.linearidade_riscos,
            "razao_contorno_hull": self.razao_contorno_hull,
            "escurecimento_local": self.escurecimento_local,
            "cauda_escura": self.cauda_escura,
            "anomalia_setorial": self.anomalia_setorial,
            "mancha_local": self.mancha_local,
            "risco_local": self.risco_local,
            "anomalia_cor_local": self.anomalia_cor_local,
            "cauda_cor": self.cauda_cor,
        }


@dataclass(slots=True)
class PerfilReferenciaVisual:
    limites: Dict[str, Tuple[float, float]] = field(default_factory=dict)
    media_atributos: Dict[str, float] = field(default_factory=dict)
    desvios_atributos: Dict[str, float] = field(default_factory=dict)
    pesos_atributos: Dict[str, float] = field(default_factory=dict)
    limiar_score_anomalia: float = 0.055
    total_amostras_calibracao: int = 0
    modelo_multivariado: Dict[str, object] = field(default_factory=dict)
    modelo_supervisionado: Dict[str, object] = field(default_factory=dict)

    def dentro_da_faixa(self, nome: str, valor: float) -> bool:
        if nome not in self.limites:
            return True
        minimo, maximo = self.limites[nome]
        return minimo <= valor <= maximo

    def peso(self, nome: str) -> float:
        return float(self.pesos_atributos.get(nome, 1.0))


@dataclass(slots=True)
class ConfiguracaoMassa:
    massa_nominal_g: float = 12.0
    tolerancia_g: float = 0.75
    desvio_padrao_conforme_g: float = 0.18
    desvio_padrao_nao_conforme_g: float = 1.10
    prob_massa_fora_em_defeito: float = 0.45


@dataclass(slots=True)
class ConfiguracaoTemposMaquina:
    intervalo_entrada_s: float = 1.0
    transporte_s: float = 0.70
    transporte_entrada_pesagem_s: float = 0.45
    pesagem_s: float = 0.50
    transporte_pesagem_visao_s: float = 0.45
    captura_s: float = 0.30
    transporte_visao_decisao_s: float = 0.55
    processamento_base_s: float = 0.18
    decisao_s: float = 0.05
    rejeicao_s: float = 0.30
    jitter_max_s: float = 0.04


@dataclass(slots=True)
class ParametrosHumanos:
    nome: str
    habilidade_visual: float = 0.92
    habilidade_metrica: float = 0.94
    resistencia_cansaco: float = 0.85
    prob_distracao_base: float = 0.025
    prob_duvida_base: float = 0.080
    sensibilidade_defeito_sutil: float = 0.82
    taxa_fadiga_por_peca: float = 0.007
    taxa_recuperacao_evento: float = 0.006
    tempo_massa_s: tuple[float, float] = (0.70, 1.20)
    tempo_geometria_s: tuple[float, float] = (0.85, 1.80)
    tempo_visual_s: tuple[float, float] = (1.00, 2.25)
    tempo_minimo_total_s: float = 2.30


@dataclass(slots=True)
class ConfiguracaoSimulacao:
    semente: int = 42
    limite_amostras: int = 40
    classe_positiva: str = "nao_conforme"
    dificuldade: str = "medio"
    competencia_humana: str = "alta"
    quantidade_humanos: int = 9
    quantidade_esteiras_maquina: int = 1
    taxa_aceite_visual: float = 0.24
    tolerancia_tamanho_relativa: float = 0.12
    tolerancia_deformacao: float = 0.18
    fator_tempo: float = 1.0
    perfil_visual_path: str = ""
    massa: ConfiguracaoMassa = field(default_factory=ConfiguracaoMassa)
    tempos_maquina: ConfiguracaoTemposMaquina = field(default_factory=ConfiguracaoTemposMaquina)
