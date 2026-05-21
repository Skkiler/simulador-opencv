"""Fábrica de objetos para montar a simulação."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
<<<<<<< HEAD
=======
from dataclasses import replace

>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
from src.domain.enums import ClasseReal
from src.domain.value_objects import ConfiguracaoSimulacao, ParametrosHumanos
from src.infrastructure.dataset.demo_factory import gerar_base_demo
from src.infrastructure.dataset.mvtec_repository import MVTecRepository
from src.infrastructure.sensors.simulated_mass_sensor import SimulatedMassSensor
from src.infrastructure.vision.opencv_vision_inspector import OpenCVVisionInspector
from src.simulation.automated_cell import AutomatedInspectionCell
from src.simulation.human_operator_model import HumanOperatorModel
from src.simulation.simulation_engine import SimulationEngine


def preparar_repositorio(caminho_dataset: Path, gerar_demo_se_necessario: bool = True) -> MVTecRepository:
    caminho_dataset = Path(caminho_dataset)
    if not caminho_dataset.exists() and gerar_demo_se_necessario:
        gerar_base_demo(caminho_dataset.parent if caminho_dataset.name == "metal_nut" else caminho_dataset)
        if not caminho_dataset.exists(): caminho_dataset = caminho_dataset / "metal_nut"
    return MVTecRepository(caminho_dataset)


def montar_simulacao(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> tuple[SimulationEngine, MVTecRepository, OpenCVVisionInspector]:
    repo = preparar_repositorio(caminho_dataset)
    amostras = repo.listar_amostras()
    conformes = [a for a in amostras if a.classe_esperada == ClasseReal.CONFORME and "train" in a.origem]
<<<<<<< HEAD
    if not conformes: conformes = [a for a in amostras if a.classe_esperada == ClasseReal.CONFORME]
    inspetor_visao = OpenCVVisionInspector(margem_relativa={"facil":0.24,"medio":0.18,"dificil":0.12}.get(config.dificuldade,0.18))
=======
    if not conformes:
        conformes = [a for a in amostras if a.classe_esperada == ClasseReal.CONFORME]

    inspetor_visao = OpenCVVisionInspector(margem_relativa=_margem_visao(config.dificuldade))
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
    inspetor_visao.calibrar(conformes)
    sensor_massa = SimulatedMassSensor(_massa_por_dificuldade(config), config.semente)
    celula = AutomatedInspectionCell(sensor_massa, inspetor_visao, config.tempos_maquina, config.semente)
    return SimulationEngine(celula, _criar_operadores(config)), repo, inspetor_visao

<<<<<<< HEAD

def _massa_por_dificuldade(config: ConfiguracaoSimulacao):
    if config.dificuldade == "facil": return replace(config.massa, prob_massa_fora_em_defeito=0.30, desvio_padrao_nao_conforme_g=0.85)
    if config.dificuldade == "dificil": return replace(config.massa, prob_massa_fora_em_defeito=0.62, desvio_padrao_nao_conforme_g=1.35)
    return config.massa


def _criar_operadores(config: ConfiguracaoSimulacao) -> list[HumanOperatorModel]:
    base = {"media":(0.88,0.90,0.76,0.045,0.080,0.80), "alta":(0.94,0.95,0.87,0.024,0.060,0.86), "elite":(0.97,0.97,0.93,0.012,0.045,0.92)}.get(config.competencia_humana, (0.94,0.95,0.87,0.024,0.060,0.86))
    n = max(1, min(9, int(config.quantidade_humanos)))
    dificuldade_bonus = {"facil":-0.010, "medio":0.0, "dificil":0.020}.get(config.dificuldade,0.0)
    ops=[]
    for i in range(n):
        ajuste = ((i % 3)-1)*0.012; linha = (i//3)*0.004
        hv,hm,res,dist,duv,sut = base
        ops.append(HumanOperatorModel(ParametrosHumanos(
            nome=f"H{i+1}", habilidade_visual=max(.70,min(.99,hv+ajuste)), habilidade_metrica=max(.70,min(.99,hm-linha)),
            resistencia_cansaco=max(.55,min(.98,res-linha)), prob_distracao_base=max(.005,dist+dificuldade_bonus+linha),
            prob_duvida_base=max(.02,duv+dificuldade_bonus*1.4), sensibilidade_defeito_sutil=max(.60,min(.98,sut-(.03 if config.dificuldade=='dificil' else 0))),
            taxa_fadiga_por_peca=0.006+(0.003 if config.dificuldade=='dificil' else 0)+linha,
        ), semente=config.semente+17*(i+1)))
    return ops
=======
    operadores = _criar_operadores(config)
    return SimulationEngine(celula, operadores), repo, inspetor_visao


def _massa_por_dificuldade(config: ConfiguracaoSimulacao):
    """Ajusta a severidade da massa simulada sem alterar o objeto original."""
    if config.dificuldade == "facil":
        return replace(config.massa, prob_massa_fora_em_defeito=0.30, desvio_padrao_nao_conforme_g=0.85)
    if config.dificuldade == "dificil":
        return replace(config.massa, prob_massa_fora_em_defeito=0.62, desvio_padrao_nao_conforme_g=1.35)
    return config.massa


def _margem_visao(dificuldade: str) -> float:
    """Ajusta o rigor geométrico do OpenCV conforme o cenário."""
    return {
        "facil": 0.24,
        "medio": 0.18,
        "dificil": 0.12,
    }.get(dificuldade, 0.18)


def _criar_operadores(config: ConfiguracaoSimulacao) -> list[HumanOperatorModel]:
    """Cria operadores competentes com variações realistas de perfil."""
    perfis = {
        "media": [
            ("Ana", 0.88, 0.90, 0.76, 0.045),
            ("Bruno", 0.86, 0.89, 0.72, 0.055),
            ("Carla", 0.90, 0.88, 0.78, 0.042),
        ],
        "alta": [
            ("Ana", 0.94, 0.95, 0.88, 0.020),
            ("Bruno", 0.91, 0.93, 0.82, 0.030),
            ("Carla", 0.96, 0.92, 0.90, 0.018),
        ],
        "elite": [
            ("Ana", 0.97, 0.97, 0.93, 0.012),
            ("Bruno", 0.95, 0.96, 0.91, 0.015),
            ("Carla", 0.98, 0.95, 0.94, 0.010),
        ],
    }
    dificuldade_bonus = {"facil": -0.010, "medio": 0.0, "dificil": 0.018}.get(config.dificuldade, 0.0)
    escolhidos = perfis.get(config.competencia_humana, perfis["alta"])
    operadores: list[HumanOperatorModel] = []
    for i, (nome, habilidade_visual, habilidade_metrica, resistencia, distracao) in enumerate(escolhidos):
        operadores.append(
            HumanOperatorModel(
                ParametrosHumanos(
                    nome=nome,
                    habilidade_visual=habilidade_visual,
                    habilidade_metrica=habilidade_metrica,
                    resistencia_cansaco=resistencia,
                    prob_distracao_base=max(0.005, distracao + dificuldade_bonus),
                    prob_duvida_base=0.060 + max(0.0, dificuldade_bonus * 2.0),
                    sensibilidade_defeito_sutil=0.84 if config.dificuldade != "dificil" else 0.78,
                ),
                semente=config.semente + 10 * (i + 1),
            )
        )
    return operadores
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
