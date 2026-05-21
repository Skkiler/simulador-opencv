"""Fábrica de objetos para montar a simulação."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from src.domain.enums import ClasseReal
from src.domain.value_objects import ConfiguracaoSimulacao, ParametrosHumanos
from src.infrastructure.dataset.demo_factory import gerar_base_demo
from src.infrastructure.dataset.mvtec_repository import MVTecRepository
from src.infrastructure.sensors.simulated_mass_sensor import SimulatedMassSensor
from src.infrastructure.vision.opencv_vision_inspector import OpenCVVisionInspector
from src.simulation.automated_cell import AutomatedInspectionCell
from src.simulation.human_operator_model import HumanOperatorModel
from src.simulation.industrial_line_engine import IndustrialLineEngine, LineOptions
from src.simulation.simulation_engine import SimulationEngine


def preparar_repositorio(caminho_dataset: Path, gerar_demo_se_necessario: bool = True) -> MVTecRepository:
    """Prepara repositório de amostras com fallback seguro para base demo."""
    caminho_dataset = Path(caminho_dataset)
    if not caminho_dataset.exists() and gerar_demo_se_necessario:
        raiz_demo = caminho_dataset.parent if caminho_dataset.name == "metal_nut" else caminho_dataset
        gerar_base_demo(raiz_demo)
        if not caminho_dataset.exists():
            caminho_dataset = caminho_dataset / "metal_nut"
    return MVTecRepository(caminho_dataset)


def montar_componentes(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> tuple[AutomatedInspectionCell, list[HumanOperatorModel], MVTecRepository, OpenCVVisionInspector]:
    """Monta célula, operadores, repositório e inspetor OpenCV calibrado."""
    repo = preparar_repositorio(caminho_dataset)
    amostras = repo.listar_amostras()
    conformes = [a for a in amostras if a.classe_esperada == ClasseReal.CONFORME and "train" in a.origem]
    if not conformes:
        conformes = [a for a in amostras if a.classe_esperada == ClasseReal.CONFORME]

    perfil_raw = str(getattr(config, "perfil_visual_path", "") or "").strip()
    perfil_path = Path(perfil_raw) if perfil_raw else None
    if perfil_path is not None and perfil_path.is_file():
        perfil = OpenCVVisionInspector.carregar_perfil(perfil_path)
        inspetor_visao = OpenCVVisionInspector(
            perfil=perfil,
            margem_relativa={"facil": 0.24, "medio": 0.18, "dificil": 0.12}.get(config.dificuldade, 0.18),
        )
    else:
        inspetor_visao = OpenCVVisionInspector(margem_relativa={"facil": 0.24, "medio": 0.18, "dificil": 0.12}.get(config.dificuldade, 0.18))
        inspetor_visao.calibrar(conformes)

    sensor_massa = SimulatedMassSensor(_massa_por_dificuldade(config), config.semente)
    celula = AutomatedInspectionCell(sensor_massa, inspetor_visao, config.tempos_maquina, config.semente)
    operadores = _criar_operadores(config)
    return celula, operadores, repo, inspetor_visao


def montar_simulacao(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> tuple[SimulationEngine, MVTecRepository, OpenCVVisionInspector]:
    """Compatibilidade: retorna SimulationEngine sequencial legado."""
    celula, operadores, repo, inspetor = montar_componentes(caminho_dataset, config)
    return SimulationEngine(celula, operadores), repo, inspetor


def montar_linha_industrial(caminho_dataset: Path, config: ConfiguracaoSimulacao, amostras) -> tuple[IndustrialLineEngine, MVTecRepository, OpenCVVisionInspector]:
    """Monta IndustrialLineEngine desacoplado da UI para simulação temporal."""
    celula, operadores, repo, inspetor = montar_componentes(caminho_dataset, config)
    engine = IndustrialLineEngine(
        celula,
        operadores,
        list(amostras),
        LineOptions(
            intervalo=max(0.20, float(config.tempos_maquina.intervalo_entrada_s)),
            fator_tempo=float(config.fator_tempo),
            quantidade_maquinas=max(1, min(3, int(config.quantidade_esteiras_maquina))),
            quantidade_humanos=max(1, min(9, int(config.quantidade_humanos))),
        ),
    )
    return engine, repo, inspetor


def _massa_por_dificuldade(config: ConfiguracaoSimulacao):
    if config.dificuldade == "facil":
        return replace(config.massa, prob_massa_fora_em_defeito=0.30, desvio_padrao_nao_conforme_g=0.85)
    if config.dificuldade == "dificil":
        return replace(config.massa, prob_massa_fora_em_defeito=0.62, desvio_padrao_nao_conforme_g=1.35)
    return config.massa


def _criar_operadores(config: ConfiguracaoSimulacao) -> list[HumanOperatorModel]:
    base = {
        "media": (0.88, 0.90, 0.76, 0.045, 0.080, 0.80),
        "alta": (0.94, 0.95, 0.87, 0.024, 0.060, 0.86),
        "elite": (0.97, 0.97, 0.93, 0.012, 0.045, 0.92),
    }.get(config.competencia_humana, (0.94, 0.95, 0.87, 0.024, 0.060, 0.86))

    n = max(1, min(9, int(config.quantidade_humanos)))
    dificuldade_bonus = {"facil": -0.010, "medio": 0.0, "dificil": 0.020}.get(config.dificuldade, 0.0)

    ops: list[HumanOperatorModel] = []
    for i in range(n):
        ajuste = ((i % 3) - 1) * 0.012
        linha = (i // 3) * 0.004
        hv, hm, res, dist, duv, sut = base
        ops.append(
            HumanOperatorModel(
                ParametrosHumanos(
                    nome=f"H{i+1}",
                    habilidade_visual=max(0.70, min(0.99, hv + ajuste)),
                    habilidade_metrica=max(0.70, min(0.99, hm - linha)),
                    resistencia_cansaco=max(0.55, min(0.98, res - linha)),
                    prob_distracao_base=max(0.005, dist + dificuldade_bonus + linha),
                    prob_duvida_base=max(0.02, duv + dificuldade_bonus * 1.4),
                    sensibilidade_defeito_sutil=max(0.60, min(0.98, sut - (0.03 if config.dificuldade == "dificil" else 0))),
                    taxa_fadiga_por_peca=0.006 + (0.003 if config.dificuldade == "dificil" else 0) + linha,
                ),
                semente=config.semente + 17 * (i + 1),
            )
        )
    return ops
