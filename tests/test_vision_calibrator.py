from pathlib import Path

from src.domain.enums import ClasseReal
from src.infrastructure.dataset.mvtec_repository import MVTecRepository
from src.infrastructure.vision.opencv_vision_inspector import OpenCVVisionInspector
from src.infrastructure.vision.vision_calibrator import VisionCalibrationWorkflow


def test_calibrador_exporta_artefatos(demo_dataset, tmp_path):
    repo = MVTecRepository(demo_dataset)
    samples = repo.listar_amostras()
    boas = [s for s in samples if s.classe_esperada == ClasseReal.CONFORME]
    assert len(boas) >= 2

    out = tmp_path / "treino"
    wf = VisionCalibrationWorkflow(OpenCVVisionInspector())
    result = wf.run(samples, out, train_ratio=0.6, val_ratio=0.2)

    assert "limiar_escolhido" in result
    for name in [
        "perfil_visual_calibrado.json",
        "metricas_validacao.json",
        "metricas_teste.json",
        "exemplos_falso_positivo.csv",
        "exemplos_falso_negativo.csv",
        "resumo_treinamento.md",
    ]:
        assert (out / name).exists(), f"faltando {name}"
